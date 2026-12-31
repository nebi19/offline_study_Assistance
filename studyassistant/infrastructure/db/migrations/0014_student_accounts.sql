-- Student accounts: each student has a school-issued ID and a password they
-- change at first sign-in, instead of choosing their class and name and typing
-- a 4-digit PIN.
--
-- PINs already printed keep working once: their hash becomes the temporary
-- password, and the student must choose their own at the next sign-in.
ALTER TABLE students RENAME COLUMN pin_hash TO password_hash;
ALTER TABLE students RENAME COLUMN failed_pins TO failed_logins;
ALTER TABLE students ADD COLUMN login_id TEXT;
ALTER TABLE students ADD COLUMN must_change_password INTEGER NOT NULL DEFAULT 1;

-- Student IDs are 6 digits from 100001, in the order students were added.
UPDATE students SET login_id = (
    SELECT printf('%06d', 100000 + r.n)
    FROM (SELECT id, ROW_NUMBER() OVER (ORDER BY created_at, id) AS n FROM students) AS r
    WHERE r.id = students.id
);
CREATE UNIQUE INDEX unique_student_login_id ON students(login_id);
