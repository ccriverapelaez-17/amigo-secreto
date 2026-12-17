-- Carga inicial de los grupos y los 21 participantes que ya tenemos.
-- Ejecutar DESPUÉS de schema.sql, una sola vez.
-- Los códigos de acá son de ejemplo: la app real genera uno distinto y
-- seguro por cada persona cuando el administrador los carga desde la pantalla
-- de administración (no hace falta escribir este SQL a mano si usas esa pantalla).

insert into grupos (nombre) values
    ('G1 - Familia Rivera Peláez'),
    ('G2 - Cristian y Valentina'),
    ('G3 - Muñoz / Castrillón'),
    ('G4 - Muñoz Chamorro'),
    ('G5 - Norbey y familia'),
    ('G6 - Salcedo / Muñoz');

-- El resto de la carga de participantes se hace desde la pantalla de
-- administración de la app (botón "Cargar participantes"), porque ahí se
-- genera automáticamente el código único y seguro de cada enlace.
