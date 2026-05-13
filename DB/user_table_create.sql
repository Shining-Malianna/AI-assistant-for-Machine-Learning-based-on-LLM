CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY CHECK(
        (user_type = 'stu' AND LENGTH(user_id) = 7) OR
        (user_type = 'teacher' AND LENGTH(user_id) = 10)
    ),
    name TEXT NOT NULL,
    password TEXT NOT NULL,
    user_type TEXT NOT NULL CHECK(user_type IN ('stu','teacher'))
);