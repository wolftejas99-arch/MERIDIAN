import json, mimetypes, re, sqlite3, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie
from app.config import HOST, PORT, SESSION_HOURS, MAX_UPLOAD_BYTES, UPLOAD_DIR, COOKIE_SECURE
from app.db import connect, init_db
from app.seed import seed
from app.security import verify_password, token

def audit(c, actor, action, details=""):
    c.execute("INSERT INTO activity(actor_id,action,details) VALUES(?,?,?)",(actor,action,details))

def jsonable(rows):
    return [dict(x) for x in rows]

class Handler(BaseHTTPRequestHandler):
    server_version = "MeridianHTTP/1.0"
    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))

    def send_json(self, data, status=200):
        body=json.dumps(data, default=str).encode()
        self.send_response(status); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body))); self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","same-origin")
        self.send_header("X-Frame-Options","DENY")
        self.end_headers(); self.wfile.write(body)

    def body(self):
        n=int(self.headers.get("Content-Length","0"))
        if n>MAX_UPLOAD_BYTES+100000: raise ValueError("Request too large")
        raw=self.rfile.read(n)
        return json.loads(raw or b"{}")

    def user(self, c):
        cookie=SimpleCookie(self.headers.get("Cookie",""))
        if "meridian_session" not in cookie: return None
        t=cookie["meridian_session"].value
        row=c.execute("""SELECT e.*,s.csrf FROM sessions s JOIN employees e ON e.id=s.employee_id
                         WHERE s.token=? AND s.expires_at>? AND e.active=1""",
                      (t,datetime.now(timezone.utc).isoformat())).fetchone()
        return dict(row) if row else None

    def require(self, c, roles=None, csrf=True):
        u=self.user(c)
        if not u: self.send_json({"error":"Authentication required"},401); return None
        if roles and u["role"] not in roles: self.send_json({"error":"Insufficient permissions"},403); return None
        if csrf and self.command not in ("GET","HEAD") and self.headers.get("X-CSRF-Token") != u["csrf"]:
            self.send_json({"error":"Invalid CSRF token"},403); return None
        return u

    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/healthz": return self.send_json({"status":"ok","service":"meridian"})
        if path=="/" or path=="/index.html": return self.static("index.html")
        if path.startswith("/static/"): return self.static(path[len("/static/"):])
        with connect() as c:
            if path=="/api/me":
                u=self.user(c)
                return self.send_json({"user":{k:u[k] for k in ("id","employee_code","name","email","role","department")},"csrf":u["csrf"]} if u else {"user":None})
            u=self.require(c,csrf=False)
            if not u:return
            q=parse_qs(urlparse(self.path).query)
            if path=="/api/dashboard":
                if u["role"]=="EMPLOYEE":
                    rows=c.execute("SELECT status,COUNT(*) n FROM requests WHERE employee_id=? GROUP BY status",(u["id"],)).fetchall()
                    req=c.execute("SELECT r.*,v.name vendor FROM requests r LEFT JOIN vendors v ON v.id=r.vendor_id WHERE employee_id=? ORDER BY r.created_at DESC LIMIT 8",(u["id"],)).fetchall()
                    return self.send_json({"counts":{r["status"]:r["n"] for r in rows},"requests":jsonable(req)})
                counts=c.execute("SELECT status,COUNT(*) n FROM requests GROUP BY status").fetchall()
                totals=c.execute("SELECT COALESCE(SUM(allocated),0) allocated,COALESCE(SUM(consumed),0) consumed FROM budgets").fetchone()
                depts=c.execute("SELECT department,allocated,consumed FROM budgets").fetchall()
                req=c.execute("SELECT r.*,e.name employee,e.department,v.name vendor FROM requests r JOIN employees e ON e.id=r.employee_id LEFT JOIN vendors v ON v.id=r.vendor_id ORDER BY r.created_at DESC LIMIT 10").fetchall()
                return self.send_json({"counts":{r["status"]:r["n"] for r in counts},"budget":dict(totals),"departments":jsonable(depts),"requests":jsonable(req),
                  "employees":c.execute("SELECT COUNT(*) FROM employees WHERE active=1").fetchone()[0],
                  "vendors":c.execute("SELECT COUNT(*) FROM vendors WHERE status='Active'").fetchone()[0]})
            if path=="/api/requests":
                sql="SELECT r.*,e.name employee,e.department,v.name vendor FROM requests r JOIN employees e ON e.id=r.employee_id LEFT JOIN vendors v ON v.id=r.vendor_id"
                args=[]
                if u["role"]=="EMPLOYEE": sql+=" WHERE r.employee_id=?"; args.append(u["id"])
                if q.get("status"): sql+=(" AND " if " WHERE " in sql else " WHERE ")+"r.status=?"; args.append(q["status"][0])
                if q.get("search"): sql+=(" AND " if " WHERE " in sql else " WHERE ")+"(r.title LIKE ? OR e.name LIKE ?)"; args += [f"%{q['search'][0]}%",f"%{q['search'][0]}%"]
                sql+=" ORDER BY r.created_at DESC"
                return self.send_json(jsonable(c.execute(sql,args).fetchall()))
            if path=="/api/vendors":
                if u["role"]!="ADMIN": return self.send_json({"error":"Admin only"},403)
                return self.send_json(jsonable(c.execute("SELECT * FROM vendors ORDER BY name").fetchall()))
            if path=="/api/employees":
                if u["role"]!="ADMIN": return self.send_json({"error":"Admin only"},403)
                return self.send_json(jsonable(c.execute("SELECT id,employee_code,name,email,role,department,active FROM employees ORDER BY name").fetchall()))
            if path=="/api/budgets":
                return self.send_json(jsonable(c.execute("SELECT * FROM budgets ORDER BY department").fetchall()))
            if path=="/api/policies":
                return self.send_json(jsonable(c.execute("SELECT * FROM policies ORDER BY id").fetchall()))
            if path=="/api/audit":
                if u["role"]!="ADMIN": return self.send_json({"error":"Admin only"},403)
                return self.send_json(jsonable(c.execute("SELECT a.*,e.name actor FROM activity a LEFT JOIN employees e ON e.id=a.actor_id ORDER BY a.id DESC LIMIT 200").fetchall()))
            return self.send_json({"error":"Not found"},404)

    def do_POST(self):
        path=urlparse(self.path).path
        try: data=self.body()
        except Exception as e: return self.send_json({"error":str(e)},400)
        with connect() as c:
            if path=="/api/login":
                email=(data.get("identity") or "").strip()
                row=c.execute("SELECT * FROM employees WHERE (email=? OR employee_code=?) AND active=1",(email,email)).fetchone()
                if not row or not verify_password(data.get("password",""),row["password_hash"]):
                    return self.send_json({"error":"Invalid credentials"},401)
                t,csrf=token(),token()
                expiry=(datetime.now(timezone.utc)+timedelta(hours=SESSION_HOURS)).isoformat()
                c.execute("INSERT INTO sessions(token,employee_id,csrf,expires_at) VALUES(?,?,?,?)",(t,row["id"],csrf,expiry))
                audit(c,row["id"],"LOGIN","Successful login")
                self.send_response(200); self.send_header("Content-Type","application/json")
                secure = "; Secure" if COOKIE_SECURE else ""
                self.send_header("Set-Cookie",f"meridian_session={t}; HttpOnly; SameSite=Strict; Path=/; Max-Age={SESSION_HOURS*3600}{secure}")
                self.send_header("Cache-Control","no-store")
                self.send_header("X-Content-Type-Options","nosniff")
                self.send_header("X-Frame-Options","DENY")
                self.end_headers()
                self.wfile.write(json.dumps({"ok":True}).encode()); return
            u=self.require(c)
            if not u:return
            if path=="/api/logout":
                cookie=SimpleCookie(self.headers.get("Cookie","")); t=cookie["meridian_session"].value if "meridian_session" in cookie else ""
                c.execute("DELETE FROM sessions WHERE token=?",(t,)); audit(c,u["id"],"LOGOUT","User logged out")
                self.send_response(200); self.send_header("Set-Cookie","meridian_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0")
                self.send_header("Content-Length","2"); self.end_headers(); self.wfile.write(b"{}"); return
            if path=="/api/requests":
                required=["title","category","justification"]
                if any(not str(data.get(k,"")).strip() for k in required): return self.send_json({"error":"Title, category and business justification are required"},400)
                try:
                    qty=int(data.get("quantity",1)); price=float(data.get("estimated_price",0))
                    if qty<1 or price<=0 or price>100000000: raise ValueError()
                except: return self.send_json({"error":"Enter a valid quantity and positive estimated price"},400)
                vendor=data.get("vendor_id") or None
                if vendor and not c.execute("SELECT id FROM vendors WHERE id=? AND status='Active'",(vendor,)).fetchone():
                    return self.send_json({"error":"Selected vendor is unavailable"},400)
                status="Submitted"
                cur=c.execute("""INSERT INTO requests(employee_id,title,category,description,quantity,estimated_price,vendor_id,justification,priority,delivery_date,status)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)""",(u["id"],data["title"].strip(),data["category"],data.get("description",""),qty,price,vendor,data["justification"],data.get("priority","Normal"),data.get("delivery_date"),status))
                audit(c,u["id"],"REQUEST_CREATED",f"Request #{cur.lastrowid}: {data['title']}")
                return self.send_json({"ok":True,"id":cur.lastrowid},201)
            m=re.fullmatch(r"/api/requests/(\d+)/decision",path)
            if m:
                if u["role"] not in ("ADMIN","MANAGER"): return self.send_json({"error":"Approver role required"},403)
                rid=int(m.group(1)); r=c.execute("SELECT * FROM requests WHERE id=?",(rid,)).fetchone()
                if not r:return self.send_json({"error":"Request not found"},404)
                if r["status"] not in ("Submitted","Pending Approval","Under Review","More Information Required"):
                    return self.send_json({"error":"This request has already been decided"},409)
                if u["role"]=="MANAGER" and u["department"] not in ("Procurement",r["employee_id"] and c.execute("SELECT department FROM employees WHERE id=?",(r["employee_id"],)).fetchone()["department"]):
                    return self.send_json({"error":"Outside your department"},403)
                decision=data.get("decision")
                mapping={"approve":"Approved","reject":"Rejected","more_info":"More Information Required"}
                if decision not in mapping:return self.send_json({"error":"Invalid decision"},400)
                reason=(data.get("reason") or "").strip()
                if decision=="reject" and len(reason)<5:return self.send_json({"error":"A rejection reason of at least 5 characters is required"},400)
                if r["estimated_price"]>=50000 and u["role"]!="ADMIN" and decision=="approve":
                    return self.send_json({"error":"High-value purchases (₹50,000+) require Admin approval"},403)
                new=mapping[decision]
                c.execute("INSERT INTO approvals(request_id,approver_id,decision,reason,previous_status,new_status) VALUES(?,?,?,?,?,?)",
                          (rid,u["id"],decision,reason,r["status"],new))
                c.execute("UPDATE requests SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",(new,rid))
                if new=="Approved":
                    dept=c.execute("SELECT department FROM employees WHERE id=?",(r["employee_id"],)).fetchone()["department"]
                    c.execute("UPDATE budgets SET consumed=consumed+? WHERE department=?",(r["estimated_price"],dept))
                audit(c,u["id"],"APPROVAL_DECISION",f"Request #{rid}: {new}. {reason}")
                return self.send_json({"ok":True,"status":new})
            if path=="/api/vendors":
                if u["role"]!="ADMIN":return self.send_json({"error":"Admin only"},403)
                if not data.get("name"):return self.send_json({"error":"Vendor name required"},400)
                c.execute("INSERT INTO vendors(name,contact_email,category,status,risk,notes) VALUES(?,?,?,?,?,?)",
                  (data["name"],data.get("contact_email"),data.get("category"),data.get("status","Active"),data.get("risk","Low"),data.get("notes","")))
                audit(c,u["id"],"VENDOR_CREATED",data["name"])
                return self.send_json({"ok":True},201)
            if path=="/api/employees":
                if u["role"]!="ADMIN":return self.send_json({"error":"Admin only"},403)
                from app.security import hash_password
                try:
                    c.execute("INSERT INTO employees(employee_code,name,email,password_hash,role,department) VALUES(?,?,?,?,?,?)",
                      (data["employee_code"],data["name"],data["email"],hash_password(data.get("password","ChangeMe123!")),data["role"],data["department"]))
                except sqlite3.IntegrityError:return self.send_json({"error":"Employee ID or email already exists"},409)
                audit(c,u["id"],"EMPLOYEE_CREATED",data["email"])
                return self.send_json({"ok":True},201)
            return self.send_json({"error":"Not found"},404)

    def static(self, name):
        base=__import__("pathlib").Path(__file__).resolve().parent.parent/"static"
        p=(base/name).resolve()
        if not str(p).startswith(str(base.resolve())) or not p.is_file():
            self.send_error(404);return
        data=p.read_bytes(); self.send_response(200)
        self.send_header("Content-Type",mimetypes.guess_type(str(p))[0] or "application/octet-stream")
        self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)

def main():
    init_db(); seed()
    print(f"MERIDIAN listening on {HOST}:{PORT}")
    ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
if __name__=="__main__": main()
