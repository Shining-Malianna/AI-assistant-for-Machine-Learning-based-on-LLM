CREATE VIEW IF NOT EXISTS questions_student AS
SELECT 
    question_id,
    chapter,
    knowledge_point,
    question_text,
    options,
    correct_answer,
    difficulty,
    tags
FROM questions;

CREATE VIEW IF NOT EXISTS questions_teacher AS
SELECT 
    question_id,
    chapter,
    knowledge_point,
    question_text,
    options,
    correct_answer,
    difficulty,
    tags,
    attempt_count,
    wrong_count
FROM questions;