CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user'
        CHECK (role IN ('user', 'admin')),
    credit_balance INTEGER NOT NULL DEFAULT 100
        CHECK (credit_balance >= 0),
    reserved_credits INTEGER NOT NULL DEFAULT 0
        CHECK (reserved_credits >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (reserved_credits <= credit_balance)
);

CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    product_name VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    input_path TEXT,
    output_path TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'queued'
        CHECK (status IN (
            'queued', 'running', 'succeeded', 'failed'
        )),
    cost INTEGER NOT NULL DEFAULT 1 CHECK (cost > 0),
    idempotency_key VARCHAR(128) NOT NULL,
    request_id VARCHAR(128),
    attempts INTEGER NOT NULL DEFAULT 0
        CHECK (attempts >= 0),
    retry_of UUID,
    lease_token UUID,
    heartbeat_at TIMESTAMPTZ,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    UNIQUE (user_id, idempotency_key),
    UNIQUE (user_id, id),
    FOREIGN KEY (user_id, retry_of)
        REFERENCES jobs(user_id, id)
);

CREATE TABLE credit_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    job_id UUID NOT NULL,
    transaction_type VARCHAR(20) NOT NULL
        CHECK (transaction_type IN (
            'reserve', 'capture', 'release'
        )),
    amount INTEGER NOT NULL CHECK (amount > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (job_id, transaction_type),
    FOREIGN KEY (user_id, job_id)
        REFERENCES jobs(user_id, id)
);

CREATE TABLE audit_logs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    event_type VARCHAR(100) NOT NULL,
    request_id VARCHAR(128),
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_jobs_user_id ON jobs(user_id);
CREATE INDEX ix_jobs_status ON jobs(status);
CREATE INDEX ix_credit_user ON credit_transactions(user_id);
CREATE INDEX ix_audit_created ON audit_logs(created_at);
