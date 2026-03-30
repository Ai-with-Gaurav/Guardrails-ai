"""Seed the Supabase database with 1000+ sample records."""

import os
import sys
import random
import hashlib
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv

load_dotenv()

from supabase import create_client

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")

client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

# --- Constants ---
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
    "Malhotra", "Kapoor",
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

COURSE_PREFIXES = {
    "Computer Science": "CS",
    "Electrical Engineering": "EE",
    "Mechanical Engineering": "ME",
    "Civil Engineering": "CE",
    "Data Science": "DS",
    "Mathematics": "MATH",
    "Physics": "PHY",
    "Chemistry": "CHEM",
    "Biology": "BIO",
    "Business": "BUS",
    "Economics": "ECON",
    "Humanities": "HUM",
}

COURSE_TITLES = {
    "CS": [
        "Introduction to Programming", "Data Structures & Algorithms",
        "Database Systems", "Operating Systems", "Computer Networks",
        "Machine Learning", "Artificial Intelligence", "Web Development",
        "Software Engineering", "Compiler Design",
    ],
    "EE": [
        "Circuit Analysis", "Digital Electronics", "Signal Processing",
        "Electromagnetic Theory", "Power Systems", "VLSI Design",
    ],
    "ME": [
        "Thermodynamics", "Fluid Mechanics", "Solid Mechanics",
        "Manufacturing Processes", "Robotics", "Heat Transfer",
    ],
    "CE": [
        "Structural Analysis", "Geotechnical Engineering",
        "Transportation Engineering", "Environmental Engineering",
    ],
    "DS": [
        "Statistics for Data Science", "Big Data Analytics",
        "Deep Learning", "Natural Language Processing",
        "Data Visualization", "Time Series Analysis",
    ],
    "MATH": [
        "Linear Algebra", "Calculus III", "Probability Theory",
        "Discrete Mathematics", "Numerical Methods",
    ],
    "PHY": [
        "Quantum Mechanics", "Classical Mechanics", "Optics",
        "Astrophysics", "Nuclear Physics",
    ],
    "CHEM": [
        "Organic Chemistry", "Inorganic Chemistry",
        "Physical Chemistry", "Biochemistry",
    ],
    "BIO": [
        "Genetics", "Microbiology", "Ecology", "Cell Biology",
    ],
    "BUS": [
        "Marketing Management", "Financial Accounting",
        "Business Strategy", "Organizational Behavior",
        "Entrepreneurship",
    ],
    "ECON": [
        "Microeconomics", "Macroeconomics", "Econometrics",
        "International Trade",
    ],
    "HUM": [
        "World Literature", "Modern Philosophy", "Art History",
        "Creative Writing",
    ],
}

INSTRUCTORS = [
    "Dr. Ramesh Krishnan", "Dr. Priya Nair", "Prof. John Anderson",
    "Dr. Sarah Mitchell", "Prof. Anil Kapoor", "Dr. Meera Desai",
    "Prof. Robert Wilson", "Dr. Emily Chen", "Prof. Vikram Sharma",
    "Dr. Lisa Thompson", "Prof. Suresh Iyer", "Dr. Amanda Rodriguez",
    "Prof. David Lee", "Dr. Kavita Mehta", "Prof. Michael Brown",
]

PAYMENT_METHODS = ["credit_card", "debit_card", "upi", "net_banking", "wallet"]
SEMESTERS = ["Fall 2024", "Spring 2025", "Fall 2025", "Spring 2026"]


def generate_email(name: str, idx: int) -> str:
    clean = name.lower().replace(" ", ".").replace("'", "")
    domains = ["university.edu", "student.univ.ac.in", "campus.edu", "univ.edu"]
    return f"{clean}{idx}@{random.choice(domains)}"


def generate_phone() -> str:
    return f"+91-{random.randint(70000, 99999)}{random.randint(10000, 99999)}"


def generate_address() -> str:
    streets = ["MG Road", "Park Street", "Brigade Road", "Nehru Nagar", "Gandhi Chowk",
               "Lake View", "Sector 15", "Rajaji Street", "Civil Lines", "Station Road"]
    cities = ["Mumbai", "Delhi", "Bangalore", "Chennai", "Hyderabad", "Pune",
              "Kolkata", "Jaipur", "Lucknow", "Ahmedabad"]
    return f"{random.randint(1, 500)}, {random.choice(streets)}, {random.choice(cities)}"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def seed_students(count: int = 400) -> list[dict]:
    print(f"Seeding {count} students...")
    students = []
    for i in range(count):
        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        dob = datetime(random.randint(1998, 2005), random.randint(1, 12), random.randint(1, 28))
        students.append({
            "name": name,
            "email": generate_email(name, i),
            "major": random.choice(MAJORS),
            "gpa": round(random.uniform(2.0, 4.0), 2),
            "enrollment_year": random.choice([2021, 2022, 2023, 2024, 2025]),
            "phone": generate_phone(),
            "address": generate_address(),
            "date_of_birth": dob.strftime("%Y-%m-%d"),
            "scholarship": random.random() < 0.2,
            "status": random.choices(
                ["active", "inactive", "graduated", "suspended"],
                weights=[70, 10, 15, 5],
            )[0],
        })

    # Insert in batches of 100
    for batch_start in range(0, len(students), 100):
        batch = students[batch_start:batch_start + 100]
        client.table("students").insert(batch).execute()
        print(f"  Inserted students {batch_start + 1}-{batch_start + len(batch)}")

    result = client.table("students").select("id").execute()
    return result.data


def seed_courses() -> list[dict]:
    print("Seeding courses...")
    courses = []
    code_counter = {}
    for dept, prefix in COURSE_PREFIXES.items():
        titles = COURSE_TITLES.get(prefix, [])
        for title in titles:
            code_counter[prefix] = code_counter.get(prefix, 100) + 1
            courses.append({
                "course_code": f"{prefix}{code_counter[prefix]}",
                "title": title,
                "department": dept,
                "credits": random.choice([2, 3, 4]),
                "instructor": random.choice(INSTRUCTORS),
                "max_capacity": random.choice([30, 40, 50, 60, 80]),
                "fee": round(random.uniform(5000, 25000), 2),
                "semester": random.choice(SEMESTERS),
                "description": f"Comprehensive course on {title} covering theoretical and practical aspects.",
            })

    client.table("courses").insert(courses).execute()
    print(f"  Inserted {len(courses)} courses")

    result = client.table("courses").select("id, fee").execute()
    return result.data


def seed_transactions(student_ids: list[dict], course_data: list[dict], count: int = 600):
    print(f"Seeding {count} transactions...")
    transactions = []
    for i in range(count):
        student = random.choice(student_ids)
        course = random.choice(course_data)
        tx_date = datetime.now() - timedelta(days=random.randint(1, 365))
        transactions.append({
            "student_id": student["id"],
            "course_id": course["id"],
            "amount": float(course["fee"]),
            "payment_method": random.choice(PAYMENT_METHODS),
            "payment_status": random.choices(
                ["completed", "pending", "failed", "refunded"],
                weights=[75, 10, 10, 5],
            )[0],
            "transaction_date": tx_date.isoformat(),
            "receipt_number": f"REC-{tx_date.strftime('%Y%m%d')}-{i:05d}",
        })

    for batch_start in range(0, len(transactions), 100):
        batch = transactions[batch_start:batch_start + 100]
        client.table("transactions").insert(batch).execute()
        print(f"  Inserted transactions {batch_start + 1}-{batch_start + len(batch)}")


def seed_app_users(student_ids: list[dict]):
    print("Seeding app users...")
    users = [
        {
            "username": "admin",
            "password_hash": hash_password("admin123"),
            "role": "admin",
            "student_id": None,
        },
        {
            "username": "viewer",
            "password_hash": hash_password("viewer123"),
            "role": "viewer",
            "student_id": None,
        },
    ]
    # Create 10 student login accounts linked to first 10 students
    for i, s in enumerate(student_ids[:10]):
        users.append({
            "username": f"student{i + 1}",
            "password_hash": hash_password(f"student{i + 1}"),
            "role": "student",
            "student_id": s["id"],
        })

    client.table("app_users").insert(users).execute()
    print(f"  Inserted {len(users)} app users")


def main():
    print("=" * 50)
    print("Seeding University Database")
    print("=" * 50)

    student_ids = seed_students(400)
    course_data = seed_courses()
    seed_transactions(student_ids, course_data, 600)
    seed_app_users(student_ids)

    print("=" * 50)
    print("Seeding complete!")
    print(f"  Students:     {len(student_ids)}")
    print(f"  Courses:      {len(course_data)}")
    print(f"  Transactions: 600")
    print(f"  App Users:    12")
    print("=" * 50)


if __name__ == "__main__":
    main()
