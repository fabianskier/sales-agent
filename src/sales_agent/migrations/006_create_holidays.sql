-- Real dates instead of fixed rules, because a decree can move a holiday or add a new one.
CREATE TABLE holidays (
    day date PRIMARY KEY,
    name text NOT NULL
);

-- The decree that may move June 12, June 20 and September 29, 2027 was not published when this was written.
INSERT INTO holidays (day, name) VALUES
    ('2026-12-25', 'Navidad'),
    ('2027-01-01', 'Año Nuevo'),
    ('2027-03-01', 'Día de los Héroes'),
    ('2027-03-25', 'Jueves Santo'),
    ('2027-03-26', 'Viernes Santo'),
    ('2027-05-01', 'Día del Trabajador'),
    ('2027-05-14', 'Independencia Nacional'),
    ('2027-05-15', 'Independencia Nacional'),
    ('2027-06-12', 'Paz del Chaco'),
    ('2027-06-20', 'Jura de la Constitución'),
    ('2027-08-15', 'Fundación de Asunción'),
    ('2027-09-29', 'Batalla de Boquerón'),
    ('2027-12-08', 'Virgen de Caacupé'),
    ('2027-12-25', 'Navidad');
