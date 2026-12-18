// Les appareils du projet. Leur état arrive en direct via dashboard/serveur.py.
// Pour ajouter un appareil : une ligne ici (même nom que celui que son programme envoie).
// chapitre : les appareils du même chapitre sont regroupés sous ce titre (les garder à la suite dans la liste).
// page (facultatif) : la page ouverte en cliquant sur l'appareil (sinon : appareil.html, caméra + journal).
// camera (facultatif) : il filme ; sa page montre la caméra, avec un menu pour choisir laquelle.
// dialogue (facultatif) : sa page montre tout ce qu'on a dit au micro, à la place de la caméra.
// schema (facultatif) : à côté de la caméra, le schéma de la molécule à construire (Atomes).
// visiteur (facultatif) : l'interaction est une page web pour le visiteur (pas de programme à lancer) : bouton « Ouvrir ».

const APPAREILS = [
  { nom: "Atomes", connexion: "Caméra de l'ordi", chapitre: "Chapitre 1 · Science", camera: true, schema: true },
  { nom: "Parabole", connexion: "Page web · clavier + casque", chapitre: "Chapitre 1 · Science", visiteur: "/parabole/" },
  { nom: "Disque", connexion: "ESP32 · Wi-Fi", chapitre: "Chapitre 3 · Philosophie" },
  { nom: "Stèle", connexion: "ESP32 · Wi-Fi", chapitre: "Chapitre 3 · Philosophie" },
  { nom: "Pinceau", connexion: "ESP32 · Wi-Fi", chapitre: "Chapitre 3 · Philosophie", page: "pinceau.html" },
  { nom: "Rover", connexion: "Bluetooth, relié au PC", chapitre: "Autre", camera: true },
  { nom: "Micro", connexion: "Micro du Mac (pour l'instant)", chapitre: "Autre", dialogue: true },
];

// Une salle = un routeur. Affiché sur la notice (notice.html), pour les devs qui branchent un ESP32.
// wifi : le réseau 2,4 GHz (l'ESP32 ne voit pas le 5 GHz). ip : celle du PC serveur de la salle.
const SALLES = [
  { chapitre: "Chapitre 1 · Science", wifi: "à remplir", motDePasse: "à remplir", ip: "à remplir", port: 8000 },
  { chapitre: "Chapitre 2 · Mythologie", wifi: "à remplir", motDePasse: "à remplir", ip: "à remplir", port: 8000 },
  { chapitre: "Chapitre 3 · Philosophie", wifi: "Cudy-F810", motDePasse: "13022495", ip: "192.168.10.226", port: 8000 },
];
