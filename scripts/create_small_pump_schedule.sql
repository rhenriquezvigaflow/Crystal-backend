CREATE TABLE IF NOT EXISTS small_pump_schedule (
    id UUID PRIMARY KEY,
    lagoon_id VARCHAR(150) NOT NULL,
    pump_id VARCHAR(150) NOT NULL,
    cycle INTEGER NOT NULL CHECK (cycle >= 1),
    monday BOOLEAN NOT NULL DEFAULT FALSE,
    tuesday BOOLEAN NOT NULL DEFAULT FALSE,
    wednesday BOOLEAN NOT NULL DEFAULT FALSE,
    thursday BOOLEAN NOT NULL DEFAULT FALSE,
    friday BOOLEAN NOT NULL DEFAULT FALSE,
    saturday BOOLEAN NOT NULL DEFAULT FALSE,
    sunday BOOLEAN NOT NULL DEFAULT FALSE,
    start_time VARCHAR(5) NOT NULL,
    end_time VARCHAR(5) NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_by VARCHAR(150) NOT NULL,
    updated_by VARCHAR(150) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_small_pump_schedule_lagoon_pump_cycle
        UNIQUE (lagoon_id, pump_id, cycle),
    CONSTRAINT ck_small_pump_schedule_start_time
        CHECK (start_time ~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'),
    CONSTRAINT ck_small_pump_schedule_end_time
        CHECK (end_time ~ '^([01][0-9]|2[0-3]):[0-5][0-9]$')
);

CREATE INDEX IF NOT EXISTS ix_small_pump_schedule_lagoon_id
    ON small_pump_schedule (lagoon_id);
CREATE INDEX IF NOT EXISTS ix_small_pump_schedule_pump_id
    ON small_pump_schedule (pump_id);
