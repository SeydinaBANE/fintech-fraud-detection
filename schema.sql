CREATE TABLE users (
  id            SERIAL PRIMARY KEY,
  nom           VARCHAR(150) NOT NULL,
  email         VARCHAR(200) UNIQUE NOT NULL,
  pays          VARCHAR(100) DEFAULT 'Sénégal',
  telephone     VARCHAR(20),
  created_at    TIMESTAMP DEFAULT NOW()
);

CREATE TABLE comptes (
  id            SERIAL PRIMARY KEY,
  user_id       INT REFERENCES users(id),
  numero        VARCHAR(30) UNIQUE NOT NULL,
  type_compte   VARCHAR(50) DEFAULT 'mobile_money',
  solde         DECIMAL(15,2) DEFAULT 0,
  created_at    TIMESTAMP DEFAULT NOW()
);

CREATE TABLE transactions (
  id              SERIAL PRIMARY KEY,
  compte_id       INT REFERENCES comptes(id),
  type_tx         VARCHAR(50) NOT NULL,
  montant         DECIMAL(15,2) NOT NULL,
  pays_origine    VARCHAR(100),
  pays_destination VARCHAR(100),
  heure           INT,
  est_fraude      INT DEFAULT 0,
  score_fraude    DECIMAL(5,4) DEFAULT 0,
  created_at      TIMESTAMP DEFAULT NOW()
);

CREATE TABLE alertes_fraude (
  id              SERIAL PRIMARY KEY,
  transaction_id  INT REFERENCES transactions(id),
  niveau          VARCHAR(20),
  rapport_llm     TEXT,
  created_at      TIMESTAMP DEFAULT NOW()
);