PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS utilisateurs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    prenom TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    mot_de_passe TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'gestionnaire',
    actif INTEGER NOT NULL DEFAULT 1,
    date_creation TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE,
    description TEXT NULL
);

CREATE TABLE IF NOT EXISTS produits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    description TEXT NULL,
    prix_unitaire REAL NOT NULL DEFAULT 0,
    seuil_alerte INTEGER NOT NULL DEFAULT 5,
    categorie_id INTEGER NOT NULL,
    FOREIGN KEY (categorie_id) REFERENCES categories(id)
);

CREATE TABLE IF NOT EXISTS stocks (
    produit_id INTEGER PRIMARY KEY,
    quantite INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mouvements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    produit_id INTEGER NOT NULL,
    utilisateur_id INTEGER NOT NULL,
    type_mouvement TEXT NOT NULL CHECK (type_mouvement IN ('entree', 'sortie')),
    quantite INTEGER NOT NULL,
    motif TEXT NULL,
    date_mouvement TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (produit_id) REFERENCES produits(id),
    FOREIGN KEY (utilisateur_id) REFERENCES utilisateurs(id)
);

INSERT INTO utilisateurs (nom, prenom, email, mot_de_passe, role, actif)
SELECT 'Admin', 'Stock', 'admin@gestion.local', '$2b$12$oIHi986b7onvga9KJ40Es.rAcjGSnhFk63TD.7qASCTKo9wyQmENS', 'admin', 1
WHERE NOT EXISTS (
    SELECT 1 FROM utilisateurs WHERE email = 'admin@gestion.local'
);

INSERT INTO categories (nom, description)
SELECT 'Informatique', 'Materiel et accessoires numeriques'
WHERE NOT EXISTS (
    SELECT 1 FROM categories WHERE nom = 'Informatique'
);

INSERT INTO categories (nom, description)
SELECT 'Bureau', 'Consommables et fournitures'
WHERE NOT EXISTS (
    SELECT 1 FROM categories WHERE nom = 'Bureau'
);

INSERT INTO produits (nom, description, prix_unitaire, seuil_alerte, categorie_id)
SELECT 'Clavier mecanique', 'Clavier pour poste de travail', 35000, 4, c.id
FROM categories c
WHERE c.nom = 'Informatique'
  AND NOT EXISTS (
      SELECT 1 FROM produits WHERE nom = 'Clavier mecanique'
  );

INSERT INTO produits (nom, description, prix_unitaire, seuil_alerte, categorie_id)
SELECT 'Ramette A4', 'Papier imprimante 80g', 4500, 10, c.id
FROM categories c
WHERE c.nom = 'Bureau'
  AND NOT EXISTS (
      SELECT 1 FROM produits WHERE nom = 'Ramette A4'
  );

INSERT INTO stocks (produit_id, quantite)
SELECT p.id, 12
FROM produits p
WHERE p.nom = 'Clavier mecanique'
  AND NOT EXISTS (
      SELECT 1 FROM stocks WHERE produit_id = p.id
  );

INSERT INTO stocks (produit_id, quantite)
SELECT p.id, 40
FROM produits p
WHERE p.nom = 'Ramette A4'
  AND NOT EXISTS (
      SELECT 1 FROM stocks WHERE produit_id = p.id
  );