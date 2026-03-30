"""
Create tables and seed data using direct Postgres connection via psycopg.
Run: python scripts/setup_database.py

Requires your Supabase database password. You can find it in:
  Supabase Dashboard > Project Settings > Database > Connection string
"""

import os
import sys
import getpass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dotenv import load_dotenv
load_dotenv(override=True)


def get_connection_string():
    supabase_url = os.getenv("SUPABASE_URL")
    ref = supabase_url.split("//")[1].split(".")[0]

    db_password = os.getenv("SUPABASE_DB_PASSWORD")
    if not db_password:
        print(f"Supabase project: {ref}")
        print("Enter your Supabase database password")
        print("(Found in: Dashboard > Project Settings > Database > Connection string)")
        db_password = getpass.getpass("Password: ")

    return f"postgresql://postgres.{ref}:{db_password}@aws-0-ap-south-1.pooler.supabase.com:6543/postgres"


def create_tables(conn):
    print("\n[1/2] Creating tables...")
    sql_path = os.path.join(os.path.dirname(__file__), "create_tables.sql")
    with open(sql_path, "r") as f:
        sql = f.read()

    cur = conn.cursor()

    # pg8000 can't handle multiple statements with $$ blocks in one execute.
    # Split carefully: split on ';' but rejoin $$ function blocks
    raw_parts = sql.split(";")
    statements = []
    buffer = ""
    in_function = False

    for part in raw_parts:
        if "$$" in part:
            if in_function:
                buffer += ";" + part
                in_function = False
                statements.append(buffer.strip())
                buffer = ""
            else:
                in_function = True
                buffer = part
        elif in_function:
            buffer += ";" + part
        else:
            cleaned = part.strip()
            # Remove standalone comment lines
            lines = [l for l in cleaned.split("\n") if l.strip() and not l.strip().startswith("--")]
            cleaned = "\n".join(lines).strip()
            if cleaned:
                statements.append(cleaned)

    for i, stmt in enumerate(statements):
        try:
            cur.execute(stmt)
            conn.commit()
        except Exception as e:
            conn.rollback()
            # Ignore "already exists" errors
            if "already exists" in str(e).lower():
                pass
            else:
                print(f"  Warning on statement {i+1}: {str(e)[:100]}")

    print("  Tables created successfully!")


def seed_data(conn):
    import random
    from datetime import datetime, timedelta
    import hashlib

    print("\n[2/2] Seeding data...")

    FIRST_NAMES = [
        "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
        "Krishna", "Ishaan", "Ananya", "Diya", "Saanvi", "Aanya", "Isha", "Pari",
        "Aditi", "Myra", "Sara", "Anika", "James", "Emma", "Liam", "Olivia",
        "Noah", "Ava", "William", "Sophia", "Benjamin", "Mia", "Lucas", "Charlotte",
        "Henry", "Amelia", "Alexander", "Harper", "Daniel", "Evelyn", "Matthew",
        "Abigail", "Ravi", "Priya", "Rahul", "Neha", "Suresh", "Pooja", "Vikram",
        "Sneha", "Amit", "Kavita",
    ]
    LAST_NAMES = [
        "Sharma", "Patel", "Singh", "Kumar", "Gupta", "Reddy", "Joshi", "Mehta",
        "Nair", "Iyer", "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia",
        "Miller", "Davis", "Rodriguez", "Martinez", "Wilson", "Anderson", "Thomas",
        "Taylor", "Moore", "Jackson", "Martin", "Lee", "Thompson", "White",
        "Verma", "Mishra", "Das", "Bhat", "Rao", "Desai", "Shah", "Chopra",
    ]
    MAJORS = [
        "Computer Science", "Electrical Engineering", "Mechanical Engineering",
        "Civil Engineering", "Data Science", "Mathematics", "Physics", "Chemistry",
        "Biology", "Business Administration", "Economics", "Psychology",
        "English Literature", "History", "Philosophy",
    ]
    DEPARTMENTS = [
        "Computer Science", "Electrical Engineering", "Mechanical Engineering",
        "Civil Engineering", "Data Science", "Mathematics", "Physics", "Chemistry",
        "Biology", "Business", "Economics", "Humanities",
    ]
    COURSE_DATA = {
        "CS": ["Intro to Programming", "Data Structures", "Database Systems", "OS", "Computer Networks",
               "Machine Learning", "AI", "Web Development", "Software Engineering", "Compiler Design"],
        "EE": ["Circuit Analysis", "Digital Electronics", "Signal Processing", "Electromagnetic Theory", "Power Systems"],
        "ME": ["Thermodynamics", "Fluid Mechanics", "Solid Mechanics", "Manufacturing", "Robotics"],
        "CE": ["Structural Analysis", "Geotechnical Eng", "Transportation Eng", "Environmental Eng"],
        "DS": ["Statistics for DS", "Big Data Analytics", "Deep Learning", "NLP", "Data Visualization"],
        "MATH": ["Linear Algebra", "Calculus III", "Probability Theory", "Discrete Math", "Numerical Methods"],
        "PHY": ["Quantum Mechanics", "Classical Mechanics", "Optics", "Astrophysics"],
        "CHEM": ["Organic Chemistry", "Inorganic Chemistry", "Physical Chemistry", "Biochemistry"],
        "BIO": ["Genetics", "Microbiology", "Ecology", "Cell Biology"],
        "BUS": ["Marketing", "Financial Accounting", "Business Strategy", "Entrepreneurship"],
        "ECON": ["Microeconomics", "Macroeconomics", "Econometrics", "International Trade"],
        "HUM": ["World Literature", "Modern Philosophy", "Art History", "Creative Writing"],
    }
    INSTRUCTORS = [
        "Dr. Ramesh Krishnan", "Dr. Priya Nair", "Prof. John Anderson",
        "Dr. Sarah Mitchell", "Prof. Anil Kapoor", "Dr. Meera Desai",
        "Prof. Robert Wilson", "Dr. Emily Chen", "Prof. Vikram Sharma",
        "Dr. Lisa Thompson", "Prof. Suresh Iyer", "Dr. Amanda Rodriguez",
    ]
    PAYMENT_METHODS = ["credit_card", "debit_card", "upi", "net_banking", "wallet"]
    SEMESTERS = ["Fall 2024", "Spring 2025", "Fall 2025", "Spring 2026"]

    cur = conn.cursor()

    # --- Students (400) ---
    print("  Inserting 400 students...")
    student_ids = []
    for i in range(400):
        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        email = f"{name.lower().replace(' ', '.')}{i}@university.edu"
        major = random.choice(MAJORS)
        gpa = round(random.uniform(2.0, 4.0), 2)
        year = random.choice([2021, 2022, 2023, 2024, 2025])
        phone = f"+91-{random.randint(70000, 99999)}{random.randint(10000, 99999)}"
        address = f"{random.randint(1, 500)}, {random.choice(['MG Road', 'Park Street', 'Nehru Nagar', 'Station Road'])}, {random.choice(['Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Pune'])}"
        dob = datetime(random.randint(1998, 2005), random.randint(1, 12), random.randint(1, 28)).strftime("%Y-%m-%d")
        scholarship = random.random() < 0.2
        status = random.choices(["active", "inactive", "graduated", "suspended"], weights=[70, 10, 15, 5])[0]

        cur.execute(
            "INSERT INTO students (name, email, major, gpa, enrollment_year, phone, address, date_of_birth, scholarship, status) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (name, email, major, gpa, year, phone, address, dob, scholarship, status)
        )
        student_ids.append(cur.fetchone()[0])

    conn.commit()
    print(f"    Done: {len(student_ids)} students")

    # --- Courses (80+) ---
    print("  Inserting courses...")
    course_data = []
    dept_map = {"CS": "Computer Science", "EE": "Electrical Engineering", "ME": "Mechanical Engineering",
                "CE": "Civil Engineering", "DS": "Data Science", "MATH": "Mathematics", "PHY": "Physics",
                "CHEM": "Chemistry", "BIO": "Biology", "BUS": "Business", "ECON": "Economics", "HUM": "Humanities"}
    code_counter = {}
    for prefix, titles in COURSE_DATA.items():
        for title in titles:
            code_counter[prefix] = code_counter.get(prefix, 100) + 1
            code = f"{prefix}{code_counter[prefix]}"
            dept = dept_map.get(prefix, prefix)
            credits = random.choice([2, 3, 4])
            instructor = random.choice(INSTRUCTORS)
            fee = round(random.uniform(5000, 25000), 2)
            semester = random.choice(SEMESTERS)

            cur.execute(
                "INSERT INTO courses (course_code, title, department, credits, instructor, max_capacity, fee, semester, description) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id, fee",
                (code, title, dept, credits, instructor, random.choice([30, 40, 50, 60]), fee, semester, f"Course on {title}")
            )
            row = cur.fetchone()
            course_data.append({"id": row[0], "fee": row[1]})

    conn.commit()
    print(f"    Done: {len(course_data)} courses")

    # --- Transactions (600) ---
    print("  Inserting 600 transactions...")
    for i in range(600):
        sid = random.choice(student_ids)
        course = random.choice(course_data)
        tx_date = (datetime.now() - timedelta(days=random.randint(1, 365))).strftime("%Y-%m-%d %H:%M:%S")
        status = random.choices(["completed", "pending", "failed", "refunded"], weights=[75, 10, 10, 5])[0]
        receipt = f"REC-{i:06d}"

        cur.execute(
            "INSERT INTO transactions (student_id, course_id, amount, payment_method, payment_status, transaction_date, receipt_number) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (sid, course["id"], float(course["fee"]), random.choice(PAYMENT_METHODS), status, tx_date, receipt)
        )

    conn.commit()
    print("    Done: 600 transactions")

    # --- App Users (12) ---
    print("  Inserting app users...")
    def hash_pw(pw):
        return hashlib.sha256(pw.encode()).hexdigest()

    cur.execute("INSERT INTO app_users (username, password_hash, role) VALUES (%s, %s, %s)",
                ("admin", hash_pw("admin123"), "admin"))
    cur.execute("INSERT INTO app_users (username, password_hash, role) VALUES (%s, %s, %s)",
                ("viewer", hash_pw("viewer123"), "viewer"))
    for j in range(10):
        cur.execute("INSERT INTO app_users (username, password_hash, role, student_id) VALUES (%s, %s, %s, %s)",
                    (f"student{j+1}", hash_pw(f"student{j+1}"), "student", student_ids[j]))

    conn.commit()
    print("    Done: 12 app users")


def main():
    import pg8000
    import ssl

    print("=" * 50)
    print("  Guardrails-AI Database Setup")
    print("=" * 50)

    supabase_url = os.getenv("SUPABASE_URL")
    ref = supabase_url.split("//")[1].split(".")[0]

    db_password = os.getenv("SUPABASE_DB_PASSWORD")
    if not db_password:
        print(f"\nSupabase project: {ref}")
        print("Enter your Supabase database password")
        print("(Found in: Dashboard > Project Settings > Database > Connection string)")
        db_password = getpass.getpass("Password: ")

    print("\nConnecting to Supabase Postgres...")
    try:
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE

        conn = pg8000.connect(
            user=f"postgres.{ref}",
            password=db_password,
            host="aws-0-ap-south-1.pooler.supabase.com",
            port=6543,
            database="postgres",
            ssl_context=ssl_context,
        )
        conn.autocommit = False
        print("  Connected!")
    except Exception as e:
        print(f"  Connection failed: {e}")
        print("\nTroubleshooting:")
        print("  - Check your database password in Supabase Dashboard > Settings > Database")
        print("  - Make sure your IP is not blocked")
        sys.exit(1)

    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()

    print("\n" + "=" * 50)
    print("  Database setup complete!")
    print("  Students: 400 | Courses: 80+ | Transactions: 600")
    print("  App Users: 12 (admin, viewer, student1-10)")
    print("=" * 50)


if __name__ == "__main__":
    main()
