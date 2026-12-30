ALTER TABLE public.jobs
ADD COLUMN IF NOT EXISTS simulation_mode TEXT NOT NULL
DEFAULT 'success'
CHECK (
    simulation_mode IN ('success', 'fail', 'retry_once')
);
