-- Insert default document categories
INSERT INTO document_categories (name, description, accessible_roles) VALUES
('HR_POLICIES', 'Human Resources policies and procedures', ARRAY['ADMIN', 'HR', 'EMPLOYEE']),
('LEAVE_POLICIES', 'Leave and time-off policies', ARRAY['ADMIN', 'HR', 'EMPLOYEE']),
('IT_POLICIES', 'IT security and usage policies', ARRAY['ADMIN', 'HR', 'EMPLOYEE']),
('ENGINEERING', 'Engineering documentation and guidelines', ARRAY['ADMIN', 'EMPLOYEE']),
('SOPs', 'Standard Operating Procedures', ARRAY['ADMIN', 'HR', 'EMPLOYEE']),
('EMPLOYEE_HANDBOOK', 'General employee handbook', ARRAY['ADMIN', 'HR', 'EMPLOYEE']),
('CONFIDENTIAL', 'Confidential HR documents', ARRAY['ADMIN', 'HR'])
ON CONFLICT (name) DO NOTHING;

-- Insert default admin user (password: Admin@123)
-- BCrypt hash for Admin@123
INSERT INTO users (username, email, password, full_name, role, department) VALUES
('admin', 'admin@acmecorp.com', '$2a$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewFX0SpBHCeXYFYq', 'System Administrator', 'ADMIN', 'IT'),
('hr_manager', 'hr@acmecorp.com', '$2a$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewFX0SpBHCeXYFYq', 'HR Manager', 'HR', 'Human Resources'),
('john_doe', 'john.doe@acmecorp.com', '$2a$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewFX0SpBHCeXYFYq', 'John Doe', 'EMPLOYEE', 'Engineering')
ON CONFLICT (username) DO NOTHING;
