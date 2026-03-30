-- =============================================
-- University Database Agent - Table Creation
-- =============================================

-- 1. Students table
CREATE TABLE IF NOT EXISTS students (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    major VARCHAR(100) NOT NULL,
    gpa NUMERIC(3,2) CHECK (gpa >= 0 AND gpa <= 4.0),
    enrollment_year INTEGER NOT NULL,
    phone VARCHAR(20),
    address TEXT,
    date_of_birth DATE,
    scholarship BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'graduated', 'suspended')),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Courses table
CREATE TABLE IF NOT EXISTS courses (
    id SERIAL PRIMARY KEY,
    course_code VARCHAR(20) UNIQUE NOT NULL,
    title VARCHAR(200) NOT NULL,
    department VARCHAR(100) NOT NULL,
    credits INTEGER CHECK (credits BETWEEN 1 AND 6),
    instructor VARCHAR(100) NOT NULL,
    max_capacity INTEGER DEFAULT 50,
    fee NUMERIC(10,2) NOT NULL,
    semester VARCHAR(20) NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Transactions table (course purchases)
CREATE TABLE IF NOT EXISTS transactions (
    id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES students(id) ON DELETE CASCADE,
    course_id INTEGER REFERENCES courses(id) ON DELETE CASCADE,
    amount NUMERIC(10,2) NOT NULL,
    payment_method VARCHAR(30) NOT NULL CHECK (payment_method IN ('credit_card', 'debit_card', 'upi', 'net_banking', 'wallet')),
    payment_status VARCHAR(20) DEFAULT 'completed' CHECK (payment_status IN ('completed', 'pending', 'failed', 'refunded')),
    transaction_date TIMESTAMPTZ DEFAULT NOW(),
    receipt_number VARCHAR(50) UNIQUE NOT NULL
);

-- 4. Guardrail logs table
CREATE TABLE IF NOT EXISTS guardrail_logs (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(100),
    user_role VARCHAR(20) NOT NULL,
    user_input TEXT,
    layer_name VARCHAR(30) NOT NULL,
    check_name VARCHAR(100) NOT NULL,
    passed BOOLEAN NOT NULL,
    details TEXT,
    blocked_reason TEXT,
    llm_response TEXT,
    tool_called VARCHAR(100),
    execution_time_ms INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 5. Users table (for auth)
CREATE TABLE IF NOT EXISTS app_users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'student', 'viewer')),
    student_id INTEGER REFERENCES students(id),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_students_major ON students(major);
CREATE INDEX IF NOT EXISTS idx_students_status ON students(status);
CREATE INDEX IF NOT EXISTS idx_transactions_student ON transactions(student_id);
CREATE INDEX IF NOT EXISTS idx_transactions_course ON transactions(course_id);
CREATE INDEX IF NOT EXISTS idx_transactions_status ON transactions(payment_status);
CREATE INDEX IF NOT EXISTS idx_guardrail_logs_session ON guardrail_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_guardrail_logs_layer ON guardrail_logs(layer_name);
CREATE INDEX IF NOT EXISTS idx_guardrail_logs_passed ON guardrail_logs(passed);
CREATE INDEX IF NOT EXISTS idx_app_users_role ON app_users(role);

-- RPC function: execute read-only SQL (used by agent)
CREATE OR REPLACE FUNCTION execute_readonly_sql(query TEXT)
RETURNS JSON
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    result JSON;
    lower_query TEXT;
BEGIN
    lower_query := LOWER(TRIM(query));

    -- Block any non-SELECT queries
    IF NOT (lower_query LIKE 'select%') THEN
        RAISE EXCEPTION 'Only SELECT queries are allowed';
    END IF;

    -- Block dangerous keywords
    IF lower_query ~ '(drop|delete|update|insert|alter|truncate|create|grant|revoke|exec|execute)' THEN
        RAISE EXCEPTION 'Dangerous SQL keywords detected';
    END IF;

    EXECUTE format('SELECT json_agg(t) FROM (%s) t', query) INTO result;
    RETURN COALESCE(result, '[]'::JSON);
END;
$$;
