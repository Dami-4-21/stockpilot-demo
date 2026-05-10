CREATE DATABASE IF NOT EXISTS gestion_stock CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE gestion_stock;

CREATE TABLE IF NOT EXISTS utilisateurs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    mot_de_passe VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'gestionnaire',
    actif TINYINT(1) NOT NULL DEFAULT 1,
    date_creation TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(150) NOT NULL UNIQUE,
    description VARCHAR(255) NULL
);

CREATE TABLE IF NOT EXISTS produits (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(150) NOT NULL,
    description TEXT NULL,
    prix_unitaire DECIMAL(12, 2) NOT NULL DEFAULT 0,
    seuil_alerte INT NOT NULL DEFAULT 5,
    categorie_id INT NOT NULL,
    CONSTRAINT fk_produits_categories
        FOREIGN KEY (categorie_id) REFERENCES categories(id)
);

CREATE TABLE IF NOT EXISTS stocks (
    produit_id INT PRIMARY KEY,
    quantite INT NOT NULL DEFAULT 0,
    CONSTRAINT fk_stocks_produits
        FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mouvements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    produit_id INT NOT NULL,
    utilisateur_id INT NOT NULL,
    type_mouvement ENUM('entree', 'sortie') NOT NULL,
    quantite INT NOT NULL,
    motif VARCHAR(255) NULL,
    date_mouvement TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_mouvements_produits
        FOREIGN KEY (produit_id) REFERENCES produits(id),
    CONSTRAINT fk_mouvements_utilisateurs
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