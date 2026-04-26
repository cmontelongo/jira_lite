-- Active: 1776711415986@@127.0.0.1@5432@jira_lite
-- schema.sql

CREATE TYPE priority_level AS ENUM ('Baja', 'Media', 'Alta', 'Crítica');
CREATE TYPE ticket_status AS ENUM ('Abierto', 'En Progreso', 'Resuelto', 'Cerrado');

CREATE TABLE usuarios (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    rol VARCHAR(50) DEFAULT 'soporte'
);

CREATE TABLE tickets (
    id SERIAL PRIMARY KEY,
    titulo VARCHAR(200) NOT NULL,
    descripcion TEXT,
    prioridad priority_level DEFAULT 'Media',
    estado ticket_status DEFAULT 'Abierto',
    creado_por INTEGER REFERENCES usuarios(id),
    asignado_a INTEGER REFERENCES usuarios(id),
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insertar datos iniciales para pruebas
INSERT INTO usuarios (nombre, email, rol) VALUES ('Admin Soporte', 'admin@local.com', 'admin');