import os
from app.db import connect
from app.security import hash_password

def seed():
    """Create a first administrator and reference data on an empty database.

    Demo accounts are created locally by default, but are disabled in production
    unless MERIDIAN_SEED_DEMO=1 is explicitly set.
    """
    production = os.environ.get("RENDER", "").lower() == "true" or os.environ.get("APP_ENV", "").lower() == "production"
    seed_demo = os.environ.get("MERIDIAN_SEED_DEMO", "0" if production else "1").lower() in ("1", "true", "yes")
    with connect() as c:
        if c.execute("SELECT COUNT(*) FROM employees").fetchone()[0] == 0:
            admin_email = os.environ.get("MERIDIAN_ADMIN_EMAIL", "").strip().lower()
            admin_password = os.environ.get("MERIDIAN_ADMIN_PASSWORD", "")
            admin_name = os.environ.get("MERIDIAN_ADMIN_NAME", "MERIDIAN Administrator").strip()
            if admin_email and admin_password:
                c.execute("INSERT INTO employees(employee_code,name,email,password_hash,role,department) VALUES(?,?,?,?,?,?)",
                          ("MB-ADMIN", admin_name, admin_email, hash_password(admin_password), "ADMIN", "Corporate"))
            elif production and not seed_demo:
                raise RuntimeError("Set MERIDIAN_ADMIN_EMAIL and MERIDIAN_ADMIN_PASSWORD in Render before deploying.")
            if seed_demo:
                people = [
                  ("MB-001","Aarav Mehta","admin@meridian.local","Admin@123","ADMIN","Corporate"),
                  ("MB-002","Priya Sharma","manager@meridian.local","Manager@123","MANAGER","Procurement"),
                  ("MB-003","Rahul Nair","employee@meridian.local","Employee@123","EMPLOYEE","Engineering"),
                  ("MB-004","Ananya Rao","employee2@meridian.local","Employee@123","EMPLOYEE","Finance"),
                ]
                for code,name,email,pw,role,dept in people:
                    c.execute("INSERT INTO employees(employee_code,name,email,password_hash,role,department) VALUES(?,?,?,?,?,?)",
                              (code,name,email,hash_password(pw),role,dept))
        if c.execute("SELECT COUNT(*) FROM vendors").fetchone()[0] == 0:
            c.executemany("INSERT INTO vendors(name,contact_email,category,status,risk) VALUES(?,?,?,?,?)", [
              ("Northstar Technologies","sales@northstar.example","IT Equipment","Active","Low"),
              ("Apex Industrial Systems","hello@apex.example","Machinery","Active","Medium"),
              ("BluePeak Office Solutions","orders@bluepeak.example","Office Supplies","Active","Low"),
              ("Vertex Cloud Services","support@vertex.example","Software","Active","Low")])
        if c.execute("SELECT COUNT(*) FROM budgets").fetchone()[0] == 0:
            c.executemany("INSERT INTO budgets(department,quarter,allocated,consumed) VALUES(?,?,?,?)", [
              ("Engineering","Q4 2026",250000,68400),("Procurement","Q4 2026",180000,92750),
              ("Finance","Q4 2026",120000,22500),("Corporate","Q4 2026",300000,146000)])
        if c.execute("SELECT COUNT(*) FROM policies").fetchone()[0] == 0:
            for i in range(1,11):
                c.execute("INSERT INTO policies(id,title,category,description,effective_date,approval_requirement) VALUES(?,?,?,?,?,?)",
                  (i,f"Procurement Policy P{i:02d}",["Financial Control","Vendor Governance","IT Security"][i%3],
                   f"Policy P{i:02d}: purchases must have a documented business need, valid budget and appropriate approval evidence.",
                   "2026-01-01","Manager approval; Admin approval for high-value purchases"))
        # Demo requests require the demo employee records; do not create them in production.
        if seed_demo and c.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 0:
            emp3 = c.execute("SELECT id FROM employees WHERE email='employee@meridian.local'").fetchone()
            emp4 = c.execute("SELECT id FROM employees WHERE email='employee2@meridian.local'").fetchone()
            vendor1 = c.execute("SELECT id FROM vendors ORDER BY id LIMIT 1").fetchone()
            vendor3 = c.execute("SELECT id FROM vendors ORDER BY id LIMIT 3").fetchall()
            if emp3 and emp4 and vendor1 and len(vendor3) >= 3:
                c.execute("INSERT INTO requests(employee_id,title,category,description,quantity,estimated_price,vendor_id,justification,priority,delivery_date,status) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                  (emp3["id"],"Engineering workstation refresh","IT Equipment","Replace ageing engineering workstations",4,64000,vendor1["id"],
                   "Required for CAD workload and improved engineering productivity","High","2027-01-15","Pending Approval"))
                c.execute("INSERT INTO requests(employee_id,title,category,description,quantity,estimated_price,vendor_id,justification,priority,delivery_date,status) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                  (emp4["id"],"Quarterly stationery replenishment","Office Supplies","Paper, folders and writing supplies",1,8500,vendor3[2]["id"],
                   "Maintain essential office inventory","Normal","2027-01-05","Approved"))
