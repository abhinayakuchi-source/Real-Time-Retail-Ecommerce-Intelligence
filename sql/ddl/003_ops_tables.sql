-- OPS layer: pipeline run tracking, incremental watermarks, validation results.

CREATE TABLE IF NOT EXISTS ops.etl_runs (
    run_id        BIGSERIAL PRIMARY KEY,
    pipeline_name TEXT        NOT NULL,
    started_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at   TIMESTAMPTZ,
    status        TEXT        NOT NULL DEFAULT 'running'
                  CHECK (status IN ('running', 'success', 'failed')),
    rows_read     BIGINT,
    rows_written  BIGINT,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS ops.etl_watermark (
    source_name     TEXT PRIMARY KEY,
    watermark_value TEXT,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ops.validation_results (
    validation_id BIGSERIAL PRIMARY KEY,
    run_id        BIGINT REFERENCES ops.etl_runs (run_id),
    table_name    TEXT        NOT NULL,
    check_name    TEXT        NOT NULL,
    passed        BOOLEAN     NOT NULL,
    details       TEXT,
    checked_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);