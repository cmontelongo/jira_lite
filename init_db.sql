CREATE ROLE user_jira_lite WITH LOGIN PASSWORD 'password_psm';
ALTER ROLE user_jira_lite CREATEDB;
CREATE DATABASE jira_lite OWNER user_jira_lite;



-- 1. Conéctate a la base de datos correcta
\c jira_lite;

-- 2. Concede permisos de uso sobre el esquema (normalmente es public)
GRANT USAGE ON SCHEMA public TO user_jira_lite;

-- 3. Concede todos los permisos sobre la tabla tickets
GRANT ALL PRIVILEGES ON TABLE tickets TO user_jira_lite;

-- 4. ¡Importante! También necesitas permisos sobre las secuencias 
-- (para que el ID autoincremental funcione al insertar nuevos tickets)
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO user_jira_lite;
