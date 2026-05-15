-- =====================================================
-- HVNH MULTI-AGENT SYSTEM - DATABASE SCHEMA
-- PostgreSQL | Version: 3.0 (English)
-- Scale: ~1,000 users
-- Tech Stack: ChromaDB, MinIO, LangChain, FastAPI
-- Tables: 16 (reduced from 22 Vietnamese version)
-- =====================================================

-- =====================================================
-- 1. USERS & AUTHENTICATION
-- =====================================================

CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id      VARCHAR(20) UNIQUE,                        -- HVNH student code
    email           VARCHAR(255) UNIQUE NOT NULL,
    phone           VARCHAR(20),
    full_name       VARCHAR(255) NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    role            VARCHAR(50) DEFAULT 'student',             -- student, admin, staff
    major_code      VARCHAR(50),                               -- TCNH, KETOAN, QTKD...
    year            INT,                                       -- Academic year (1-4)
    faculty         VARCHAR(255),
    avatar_url      TEXT,
    is_active       BOOLEAN DEFAULT true,
    email_verified  BOOLEAN DEFAULT false,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_login_at   TIMESTAMP WITH TIME ZONE
);

CREATE TABLE sessions (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID REFERENCES users(id) ON DELETE CASCADE,
    token_hash  VARCHAR(255) NOT NULL,
    device_info JSONB,                                         -- browser, OS, IP
    expires_at  TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at  TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_sessions_user_id ON sessions(user_id);
CREATE INDEX idx_sessions_token   ON sessions(token_hash);

-- =====================================================
-- 2. AI AGENTS CONFIGURATION
-- =====================================================

CREATE TABLE agents (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_code    VARCHAR(50) UNIQUE NOT NULL,                 -- job, research, regulation...
    name          VARCHAR(255) NOT NULL,
    description   TEXT,
    system_prompt TEXT NOT NULL,
    model_config  JSONB,                                       -- {model, temperature, max_tokens}
    status        VARCHAR(50) DEFAULT 'active',                -- active, paused, maintenance
    category      VARCHAR(100),                               -- academic, administrative, career
    display_order INT DEFAULT 0,
    created_at    TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at    TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- 3. MAJORS & COURSES (for Subject Router)
-- =====================================================

CREATE TABLE majors (
    code          VARCHAR(50) PRIMARY KEY,                     -- TCNH, KETOAN, QTKD...
    name          VARCHAR(255) NOT NULL,
    faculty       VARCHAR(255),
    description   TEXT,
    display_order INT DEFAULT 0,
    created_at    TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE courses (
    code             VARCHAR(50) PRIMARY KEY,
    name             VARCHAR(255) NOT NULL,
    major_code       VARCHAR(50) REFERENCES majors(code),
    credits          INT DEFAULT 3,
    suggested_semester INT,                                    -- Suggested semester (1-8)
    course_type      VARCHAR(50),                              -- required, elective, foundation
    description      TEXT,
    syllabus_url     TEXT,
    chroma_collection VARCHAR(255),                            -- ChromaDB collection for this course
    is_active        BOOLEAN DEFAULT true,
    created_at       TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE course_enrollments (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID REFERENCES users(id) ON DELETE CASCADE,
    course_code   VARCHAR(50) REFERENCES courses(code),
    semester      VARCHAR(20),                                 -- e.g. 2025-2026-1
    midterm_score FLOAT,
    final_score   FLOAT,
    total_score   FLOAT,
    status        VARCHAR(50) DEFAULT 'enrolled',              -- enrolled, completed, dropped
    enrolled_at   TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_enrollments_user   ON course_enrollments(user_id);
CREATE INDEX idx_enrollments_course ON course_enrollments(course_code);
CREATE INDEX idx_courses_major      ON courses(major_code);

-- =====================================================
-- 4. CONVERSATIONS & MESSAGES
-- =====================================================

CREATE TABLE conversations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID REFERENCES users(id) ON DELETE CASCADE,
    agent_id        UUID REFERENCES agents(id) ON DELETE SET NULL,
    title           VARCHAR(500),
    summary         TEXT,
    status          VARCHAR(50) DEFAULT 'active',              -- active, archived, deleted
    metadata        JSONB,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_message_at TIMESTAMP WITH TIME ZONE
);

CREATE TABLE messages (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id   UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role              VARCHAR(50) NOT NULL,                    -- user, assistant, system, tool
    content           TEXT NOT NULL,
    agent_id          UUID REFERENCES agents(id),

    -- LLM metadata
    tokens_used       INT,
    latency_ms        INT,
    model_used        VARCHAR(100),
    tool_calls        JSONB,                                   -- List of LangGraph tool calls
    retrieved_context JSONB,                                   -- Chunks retrieved from ChromaDB

    created_at        TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_conversations_user_id   ON conversations(user_id);
CREATE INDEX idx_conversations_agent_id  ON conversations(agent_id);
CREATE INDEX idx_conversations_updated   ON conversations(user_id, updated_at DESC);
CREATE INDEX idx_messages_conversation   ON messages(conversation_id, created_at);
CREATE INDEX idx_messages_content_fts    ON messages USING gin(to_tsvector('simple', content));

-- =====================================================
-- 5. FEEDBACK (User + RAGAS metrics merged)
-- =====================================================

CREATE TABLE message_feedback (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id    UUID REFERENCES messages(id) ON DELETE CASCADE,
    user_id       UUID REFERENCES users(id),
    rating        INT CHECK (rating >= 1 AND rating <= 5),
    feedback_type VARCHAR(50),                                 -- helpful, not_helpful, wrong, harmful
    comment       TEXT,

    -- Optional RAGAS auto-evaluation (nullable)
    faithfulness      FLOAT,                                   -- 0-1: answer matches context
    answer_relevancy  FLOAT,                                   -- 0-1: answer relevant to question
    context_precision FLOAT,                                   -- 0-1: retrieved chunks are precise
    context_recall    FLOAT,                                   -- 0-1: chunks cover the answer

    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_feedback_message ON message_feedback(message_id);

-- =====================================================
-- 6. KNOWLEDGE BASE & DOCUMENTS
-- =====================================================

CREATE TABLE documents (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id          UUID REFERENCES agents(id),
    title             VARCHAR(500) NOT NULL,
    content           TEXT,
    doc_type          VARCHAR(100),                            -- pdf, web_page, article, regulation
    source_url        TEXT,
    minio_path        TEXT,                                    -- Path in MinIO object storage

    -- Metadata
    author            VARCHAR(255),
    published_at      DATE,
    language          VARCHAR(10) DEFAULT 'vi',
    tags              TEXT[],

    -- Processing
    processing_status VARCHAR(50) DEFAULT 'pending',           -- pending, processing, done, failed
    chunk_count       INT,
    chroma_collection VARCHAR(255),                            -- ChromaDB collection name

    created_at        TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_indexed_at   TIMESTAMP WITH TIME ZONE
);

CREATE TABLE document_chunks (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INT NOT NULL,
    content     TEXT NOT NULL,
    metadata    JSONB,                                         -- page, section, position
    chroma_id   VARCHAR(255),                                  -- ChromaDB vector ID
    created_at  TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_documents_agent         ON documents(agent_id);
CREATE INDEX idx_documents_type          ON documents(doc_type);
CREATE INDEX idx_documents_status        ON documents(agent_id, processing_status);
CREATE INDEX idx_documents_content_fts   ON documents USING gin(to_tsvector('simple', content));
CREATE INDEX idx_chunks_document         ON document_chunks(document_id);

CREATE INDEX idx_chunks_document         ON document_chunks(document_id);

-- =====================================================
-- 7. EVENTS & SCHOLARSHIPS (New in v3.1)
-- =====================================================

CREATE TABLE events (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id          VARCHAR(50) UNIQUE NOT NULL,             -- Human-readable ID
    title             VARCHAR(500) NOT NULL,
    description       TEXT,
    date              TIMESTAMP WITH TIME ZONE,
    location          VARCHAR(255),
    capacity          INT DEFAULT 0,
    registered        INT DEFAULT 0,
    credit_points     INT DEFAULT 0,                           -- RL points
    category          VARCHAR(100),                            -- workshop, seminar, sports
    status            VARCHAR(50) DEFAULT 'upcoming',          -- upcoming, ongoing, ended
    banner_url        TEXT,
    is_active         BOOLEAN DEFAULT true,
    created_at        TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE event_registrations (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id          VARCHAR(50) REFERENCES events(event_id) ON DELETE CASCADE,
    event_name        VARCHAR(500),
    ho_va_ten         VARCHAR(255) NOT NULL,
    ma_sinh_vien      VARCHAR(20) NOT NULL,
    so_dien_thoai     VARCHAR(20),
    email             VARCHAR(255),
    lop_khoa_hoc      VARCHAR(255),
    created_at        TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE scholarships (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title             VARCHAR(500) NOT NULL,
    provider          VARCHAR(255) NOT NULL,
    amount            VARCHAR(255),
    description       TEXT,
    deadline          TIMESTAMP WITH TIME ZONE,
    gpa_required      FLOAT DEFAULT 0.0,
    category          VARCHAR(50) DEFAULT 'internal',          -- internal, external
    status            VARCHAR(50) DEFAULT 'open',              -- open, closed, draft
    applicants        INT DEFAULT 0,
    banner_url        TEXT,
    is_active         BOOLEAN DEFAULT true,
    created_at        TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE scholarship_applications (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scholarship_id    UUID REFERENCES scholarships(id) ON DELETE CASCADE,
    scholarship_title VARCHAR(500),
    full_name         VARCHAR(255) NOT NULL,
    student_id        VARCHAR(20) NOT NULL,
    email             VARCHAR(255),
    phone             VARCHAR(20),
    gpa               FLOAT,
    reason            TEXT,
    created_at        TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_events_id ON events(event_id);
CREATE INDEX idx_event_reg_event ON event_registrations(event_id);
CREATE INDEX idx_scholarship_apps ON scholarship_applications(scholarship_id);

-- =====================================================
-- 8. WEB SCRAPING (n8n integration)
-- =====================================================

CREATE TABLE scrape_jobs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id        UUID REFERENCES agents(id),
    name            VARCHAR(255) NOT NULL,
    source_url      TEXT NOT NULL,
    scrape_config   JSONB,                                     -- selectors, filters, headers
    cron_schedule   VARCHAR(100),                              -- Cron expression
    status          VARCHAR(50) DEFAULT 'active',              -- active, paused, error
    last_run_at     TIMESTAMP WITH TIME ZONE,
    next_run_at     TIMESTAMP WITH TIME ZONE,
    success_count   INT DEFAULT 0,
    failure_count   INT DEFAULT 0,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE scrape_runs (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id           UUID REFERENCES scrape_jobs(id) ON DELETE CASCADE,
    started_at       TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    completed_at     TIMESTAMP WITH TIME ZONE,
    status           VARCHAR(50),                              -- running, done, failed
    docs_fetched     INT DEFAULT 0,
    docs_added       INT DEFAULT 0,
    error_log        TEXT,
    extra_data       JSONB
);

CREATE INDEX idx_scrape_jobs_agent ON scrape_jobs(agent_id);
CREATE INDEX idx_scrape_runs_job   ON scrape_runs(job_id);

CREATE INDEX idx_scrape_runs_job   ON scrape_runs(job_id);

-- =====================================================
-- 9. ANALYTICS & USAGE
-- =====================================================

CREATE TABLE usage_events (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID REFERENCES users(id),
    agent_id        UUID REFERENCES agents(id),
    conversation_id UUID REFERENCES conversations(id),
    event_type      VARCHAR(100),                              -- start_chat, send_message, feedback
    tokens_used     INT,
    latency_ms      INT,
    cost_usd        DECIMAL(10, 6),
    device_type     VARCHAR(50),
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_usage_user    ON usage_events(user_id);
CREATE INDEX idx_usage_agent   ON usage_events(agent_id);
CREATE INDEX idx_usage_created ON usage_events(created_at);

CREATE INDEX idx_usage_created ON usage_events(created_at);

-- =====================================================
-- 10. NOTIFICATIONS
-- =====================================================

CREATE TABLE notifications (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id           UUID REFERENCES users(id) ON DELETE CASCADE,
    notification_type VARCHAR(50) NOT NULL,                    -- system, agent_reply, scholarship_alert
    title             VARCHAR(255),
    content           TEXT,
    action_url        TEXT,
    is_read           BOOLEAN DEFAULT false,
    priority          VARCHAR(20) DEFAULT 'normal',            -- low, normal, high, urgent
    created_at        TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    read_at           TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_notifications_user    ON notifications(user_id);
CREATE INDEX idx_notifications_unread  ON notifications(user_id, is_read);

CREATE INDEX idx_notifications_unread  ON notifications(user_id, is_read);

-- =====================================================
-- 11. SYSTEM CONFIG & AUDIT
-- =====================================================

CREATE TABLE system_configs (
    key         VARCHAR(255) PRIMARY KEY,
    value       JSONB NOT NULL,
    description TEXT,
    updated_by  UUID REFERENCES users(id),
    updated_at  TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE audit_logs (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID REFERENCES users(id),
    action      VARCHAR(100) NOT NULL,                         -- create, update, delete
    entity_type VARCHAR(100),                                  -- agent, document, user
    entity_id   UUID,
    old_value   JSONB,
    new_value   JSONB,
    ip_address  INET,
    created_at  TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_user   ON audit_logs(user_id);
CREATE INDEX idx_audit_entity ON audit_logs(entity_type, entity_id);

CREATE INDEX idx_audit_entity ON audit_logs(entity_type, entity_id);

-- =====================================================
-- 12. TRIGGERS
-- =====================================================

CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated         BEFORE UPDATE ON users         FOR EACH ROW EXECUTE FUNCTION update_timestamp();
CREATE TRIGGER trg_agents_updated        BEFORE UPDATE ON agents        FOR EACH ROW EXECUTE FUNCTION update_timestamp();
CREATE TRIGGER trg_conversations_updated BEFORE UPDATE ON conversations FOR EACH ROW EXECUTE FUNCTION update_timestamp();
CREATE TRIGGER trg_documents_updated     BEFORE UPDATE ON documents     FOR EACH ROW EXECUTE FUNCTION update_timestamp();
CREATE TRIGGER trg_events_updated        BEFORE UPDATE ON events        FOR EACH ROW EXECUTE FUNCTION update_timestamp();
CREATE TRIGGER trg_scholarships_updated  BEFORE UPDATE ON scholarships  FOR EACH ROW EXECUTE FUNCTION update_timestamp();
CREATE TRIGGER trg_scrape_jobs_updated   BEFORE UPDATE ON scrape_jobs   FOR EACH ROW EXECUTE FUNCTION update_timestamp();

-- Auto-set conversation title from first user message
CREATE OR REPLACE FUNCTION set_conversation_title()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.role = 'user' AND (SELECT title FROM conversations WHERE id = NEW.conversation_id) IS NULL THEN
        UPDATE conversations SET title = LEFT(NEW.content, 100) || '...' WHERE id = NEW.conversation_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_auto_conversation_title
    AFTER INSERT ON messages
    FOR EACH ROW EXECUTE FUNCTION set_conversation_title();

    FOR EACH ROW EXECUTE FUNCTION set_conversation_title();

-- =====================================================
-- 13. VIEWS
-- =====================================================

CREATE VIEW agent_performance_summary AS
SELECT
    a.id,
    a.name,
    COUNT(DISTINCT c.id)      AS total_conversations,
    COUNT(m.id)               AS total_messages,
    AVG(m.latency_ms)         AS avg_latency_ms,
    AVG(f.rating)             AS avg_rating,
    AVG(f.faithfulness)       AS avg_faithfulness,
    AVG(f.answer_relevancy)   AS avg_answer_relevancy
FROM agents a
LEFT JOIN conversations c ON a.id = c.agent_id
LEFT JOIN messages m ON c.id = m.conversation_id AND m.role = 'assistant'
LEFT JOIN message_feedback f ON m.id = f.message_id
GROUP BY a.id, a.name;

CREATE VIEW daily_usage_stats AS
SELECT
    DATE(created_at)                    AS date,
    agent_id,
    COUNT(DISTINCT user_id)             AS unique_users,
    COUNT(DISTINCT conversation_id)     AS total_conversations,
    SUM(tokens_used)                    AS total_tokens,
    SUM(cost_usd)                       AS total_cost_usd
FROM usage_events
GROUP BY DATE(created_at), agent_id;

GROUP BY DATE(created_at), agent_id;

-- =====================================================
-- 14. SEED DATA - AGENTS
-- =====================================================

INSERT INTO agents (agent_code, name, description, system_prompt, category, display_order) VALUES
('router',     'Router Agent',          'Classify intent and route to the right agent',
 'You are a smart routing agent. Analyze the student query, identify the intent, and route to the appropriate specialized agent. Do not answer directly.',
 'system', 0),

('job',        'Job Matching Agent',    'CV evaluation and career advisory for banking students',
 'You are a career advisor specializing in Finance & Banking. Help students evaluate their CV against job descriptions and provide actionable advice.',
 'career', 1),

('research',   'Research Agent',        'Support academic research: papers, outlines, comparisons',
 'You are an academic research assistant for Banking Academy of Vietnam. Help students find papers, create research outlines, and compare documents.',
 'academic', 2),

('regulation', 'Regulation Q&A Agent', 'Answer questions about HVNH policies and regulations (RAG)',
 'You are a HVNH regulation expert. Answer questions about academic policies, scholarships, and regulations using the provided knowledge base.',
 'administrative', 3),

('course',     'Course Advisor Agent',  'Subject routing and academic Q&A by major and course',
 'You are a HVNH academic advisor. Route questions to the correct subject knowledge base based on the student major and enrolled courses.',
 'academic', 4),

('scholarship','Scholarship Agent',     'Scholarship info and application guidance',
 'You are a scholarship advisor for HVNH students. Provide up-to-date scholarship information and guide students through the application process.',
 'academic', 5),

('admin',      'Administrative Agent',  'Administrative procedures and paperwork guidance',
 'You are an HVNH administrative assistant. Guide students step-by-step through procedures like enrollment, transcripts, leave of absence, and transfers.',
 'administrative', 6);

  'administrative', 6);

-- =====================================================
-- 15. SEED DATA - MAJORS
-- =====================================================

INSERT INTO majors (code, name, faculty, display_order) VALUES
('TCNH',     'Finance & Banking',                'Faculty of Finance',          1),
('KETOAN',   'Accounting & Auditing',            'Faculty of Accounting',       2),
('QTKD',     'Business Administration',          'Faculty of Business',         3),
('HTTTQL',   'Management Information Systems',   'Faculty of Information Tech',  4),
('MARKETING','Marketing',                        'Faculty of Marketing',         5),
('KINHTE',   'Economics',                        'Faculty of Economics',         6),
('LUATKT',   'Business Law',                     'Faculty of Law',              7);

('LUATKT',   'Business Law',                     'Faculty of Law',              7);

-- =====================================================
-- 16. SEED DATA - COURSES (Finance & Banking sample)
-- =====================================================

INSERT INTO courses (code, name, major_code, credits, suggested_semester, course_type, chroma_collection) VALUES
('TCNH101', 'Corporate Finance',              'TCNH',   3, 3, 'required', 'course_tcnh101'),
('TCNH102', 'Commercial Banking',             'TCNH',   3, 4, 'required', 'course_tcnh102'),
('TCNH103', 'Stock Market',                   'TCNH',   3, 5, 'required', 'course_tcnh103'),
('TCNH104', 'Financial Risk Management',      'TCNH',   3, 5, 'required', 'course_tcnh104'),
('TCNH105', 'International Payments',         'TCNH',   3, 6, 'required', 'course_tcnh105'),
('TCNH106', 'Financial Analysis',             'TCNH',   3, 4, 'required', 'course_tcnh106'),
('TCNH107', 'Bank Credit',                    'TCNH',   3, 5, 'required', 'course_tcnh107'),
('TCNH108', 'International Finance',          'TCNH',   3, 6, 'elective', 'course_tcnh108'),
('TCNH109', 'Fintech & Digital Banking',      'TCNH',   2, 7, 'elective', 'course_tcnh109'),
('KT101',   'Accounting Principles',          'KETOAN', 3, 2, 'required', 'course_kt101'),
('KT102',   'Financial Accounting I',         'KETOAN', 3, 3, 'required', 'course_kt102'),
('KT103',   'Financial Accounting II',        'KETOAN', 3, 4, 'required', 'course_kt103'),
('KT104',   'Managerial Accounting',          'KETOAN', 3, 5, 'required', 'course_kt104'),
('KT105',   'Auditing',                       'KETOAN', 3, 5, 'required', 'course_kt105'),
('QTKD101', 'Management Principles',          'QTKD',   3, 2, 'required', 'course_qtkd101'),
('QTKD102', 'Human Resource Management',      'QTKD',   3, 4, 'required', 'course_qtkd102'),
('QTKD103', 'Strategic Management',           'QTKD',   3, 5, 'required', 'course_qtkd103'),
('CSN01',   'Microeconomics',                 NULL,     3, 1, 'foundation','course_csn01'),
('CSN02',   'Macroeconomics',                 NULL,     3, 1, 'foundation','course_csn02'),
('CSN03',   'Money & Banking',                NULL,     3, 2, 'foundation','course_csn03'),
('CSN04',   'Financial Theory',               NULL,     3, 2, 'foundation','course_csn04');

('CSN04',   'Financial Theory',               NULL,     3, 2, 'foundation','course_csn04');

-- =====================================================
-- 17. SYSTEM CONFIGURATION DEFAULTS
-- =====================================================

INSERT INTO system_configs (key, value, description) VALUES
('chromadb_host',       '"localhost"',        'ChromaDB server host'),
('chromadb_port',       '8001',               'ChromaDB server port'),
('minio_endpoint',      '"localhost:9000"',   'MinIO endpoint'),
('minio_bucket',        '"hvnh-documents"',   'MinIO bucket for documents'),
('openai_model',        '"gpt-4o-mini"',      'Default OpenAI model'),
('embedding_model',     '"text-embedding-3-small"', 'Embedding model'),
('chunk_size',          '800',                'Text chunk size (chars)'),
('chunk_overlap',       '100',                'Overlap between chunks (chars)'),
('max_response_tokens', '2000',               'Max tokens for agent response');

-- =====================================================
-- END OF SCHEMA
-- =====================================================
