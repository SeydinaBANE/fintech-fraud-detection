INSERT INTO users (nom, email, pays, telephone) VALUES
  ('Moussa Diallo',   'moussa@gmail.com',   'Sénégal', '+221771234567'),
  ('Aminata Traoré',  'aminata@gmail.com',  'Mali',    '+22376543210'),
  ('Kofi Asante',     'kofi@gmail.com',     'Ghana',   '+23320987654'),
  ('Fatima Ndiaye',   'fatima@gmail.com',   'Sénégal', '+221789876543'),
  ('Ibrahim Touré',   'ibrahim@gmail.com',  'Guinée',  '+224621234567');

INSERT INTO comptes (user_id, numero, type_compte, solde) VALUES
  (1, 'SN-001-2024', 'mobile_money',  850000),
  (2, 'ML-002-2024', 'mobile_money',  320000),
  (3, 'GH-003-2024', 'bank_account', 2400000),
  (4, 'SN-004-2024', 'mobile_money',  175000),
  (5, 'GN-005-2024', 'mobile_money',   95000);

INSERT INTO transactions (compte_id, type_tx, montant, pays_origine, pays_destination, heure, est_fraude, score_fraude) VALUES
  (1, 'transfert',  25000,   'Sénégal', 'Mali',    14, 0, 0.05),
  (1, 'paiement',   12000,   'Sénégal', 'Sénégal',  9, 0, 0.03),
  (2, 'transfert',  80000,   'Mali',    'Sénégal', 11, 0, 0.08),
  (3, 'retrait',   150000,   'Ghana',   'Ghana',   15, 0, 0.06),
  (4, 'paiement',    8500,   'Sénégal', 'Sénégal', 10, 0, 0.04),
  (1, 'transfert', 950000,   'Sénégal', 'Russie',   3, 1, 0.94),
  (2, 'retrait',   480000,   'Mali',    'Mali',     2, 1, 0.87),
  (3, 'transfert', 1200000,  'Ghana',   'Chine',    4, 1, 0.91),
  (4, 'paiement',  320000,   'Sénégal', 'Nigeria',  1, 1, 0.88),
  (5, 'transfert', 750000,   'Guinée',  'Dubai',    3, 1, 0.92);