-- Read-only inventory. No personal data, credentials or writes.
SELECT DATABASE() AS selected_database;
SELECT table_name, column_name, column_type, is_nullable, column_key
FROM information_schema.columns
WHERE table_schema = DATABASE()
  AND table_name IN ('hospitals','departments','interns','matching_runs',
                     'matching_assignments','mm_users','mm_positions',
                     'mm_tracking','mm_events','mm_feedback')
ORDER BY table_name, ordinal_position;
