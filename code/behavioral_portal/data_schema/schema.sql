CREATE DATABASE IF NOT EXISTS behavioral_test;
USE behavioral_test;

-- Table for candidates
CREATE TABLE IF NOT EXISTS candidates (
    candidate_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    submission_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table for questions
CREATE TABLE IF NOT EXISTS questions (
    question_id INT AUTO_INCREMENT PRIMARY KEY,
    scenario TEXT NOT NULL,
    status ENUM('active', 'inactive') DEFAULT 'active'
);

-- Table for options linked to questions
CREATE TABLE IF NOT EXISTS options (
    option_id INT AUTO_INCREMENT PRIMARY KEY,
    question_id INT NOT NULL,
    label VARCHAR(1) NOT NULL,
    text TEXT NOT NULL,
    score INT NOT NULL,
    FOREIGN KEY (question_id) REFERENCES questions(question_id) ON DELETE CASCADE
);

-- Table to store candidate answers
CREATE TABLE IF NOT EXISTS answers (
    answer_id INT AUTO_INCREMENT PRIMARY KEY,
    candidate_id INT NOT NULL,
    question_id INT NOT NULL,
    option_id INT NOT NULL,
    score INT NOT NULL,
    FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id),
    FOREIGN KEY (question_id) REFERENCES questions(question_id)
);

-- Table for score interpretations
CREATE TABLE IF NOT EXISTS interpretations (
    interpretation_id INT AUTO_INCREMENT PRIMARY KEY,
    min_score INT NOT NULL,
    max_score INT NOT NULL,
    interpretation_text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS results (
    result_id INT AUTO_INCREMENT PRIMARY KEY,
    candidate_id INT NOT NULL,
    total_score INT NOT NULL,
    interpretation_text TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id) ON DELETE CASCADE
);

-- Table for HR users
CREATE TABLE IF NOT EXISTS hr_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL
);

INSERT INTO candidates (name, email)
VALUES
  ('Alice Test', 'alice_test@gmail.com'),
  ('Bob Test', 'bob_test@gmail.com'),
  ('Charlie Test', 'charlie_test@gmail.com'),
  ('Diana Test', 'diana_test@gmail.com'),
  ('Evan Test', 'evan_test@gmail.com');
  