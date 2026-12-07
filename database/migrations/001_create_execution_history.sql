
CREATE TABLE IF NOT EXISTS execution_history (
    id BIGSERIAL PRIMARY KEY,

    report_date DATE NOT NULL,

    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,

    status VARCHAR(16) NOT NULL DEFAULT 'RUNNING',

    attempts INTEGER NOT NULL DEFAULT 0,

    duration_seconds NUMERIC(12, 3),

    error_message TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT execution_history_status_check
        CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED')),

    CONSTRAINT execution_history_attempts_check
        CHECK (attempts >= 0),

    CONSTRAINT execution_history_duration_check
        CHECK (duration_seconds IS NULL OR duration_seconds >= 0),

    CONSTRAINT execution_history_completion_check
        CHECK (
            (status = 'RUNNING' AND finished_at IS NULL)
            OR
            (status IN ('SUCCESS', 'FAILED') AND finished_at IS NOT NULL)
        )
);

CREATE INDEX IF NOT EXISTS idx_execution_history_report_date
    ON execution_history (report_date);

CREATE INDEX IF NOT EXISTS idx_execution_history_status
    ON execution_history (status);

CREATE INDEX IF NOT EXISTS idx_execution_history_started_at
    ON execution_history (started_at DESC);
