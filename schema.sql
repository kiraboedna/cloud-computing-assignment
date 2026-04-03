-- ─────────────────────────────────────────────
-- Task Manager  –  Database Schema & Sample Data
-- ─────────────────────────────────────────────

CREATE DATABASE IF NOT EXISTS railway;
USE railway;

CREATE TABLE IF NOT EXISTS tasks (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    status      ENUM('pending','in_progress','done') DEFAULT 'pending',
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Sample data
INSERT INTO tasks (title, description, status) VALUES
('Set up Railway project',  'Create account and link GitHub repo',        'done'),
('Connect MySQL database',  'Provision MySQL on Railway, add env vars',   'done'),
('Implement CRUD API',      'Build Flask endpoints for task management',  'in_progress'),
('Write project report',    'Document deployment process and reflection', 'pending'),
('Test all endpoints',      'Use curl or Postman to verify each route',   'pending');
``