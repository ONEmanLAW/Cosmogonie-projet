// Tous les réglages de Parabole. On modifie ici, puis on recharge la page (Cmd+R).
//
// Le principe : le visiteur se déplace dans un espace invisible avec les 4 flèches du clavier.
// Quelque part se cache la fréquence à capter. Plus il s'en approche, plus le grésillement de la radio
// est fort, rapide et aigu. Dans son périmètre : le son est au maximum et le déplacement se bloque.

const REGLAGES = {
  // ----- L'espace (des unités imaginaires) -----
  taille: 160,                 // un carré de 160 x 160 (assez grand pour cacher le signal loin du départ)
  depart: { x: 80, y: 80 },    // le visiteur part du centre
  vitesse: 12,                 // unités par seconde quand on garde une flèche enfoncée (aller au signal : ~6 s en ligne droite)

  // ----- La fréquence à capter -----
  cible: null,                 // null = tirée au hasard à chaque partie ; ou une position fixe : { x: 80, y: 20 }
  niveauMaxDepart: 3,          // tirée au hasard : assez loin pour qu'au départ la jauge soit au plus à ce niveau
                               // (sur jauge.cases barres), mais à portée pour qu'on entende déjà un peu le signal
  rayon: 5,                    // son périmètre : dedans, signal capté et déplacement bloqué
  portee: 75,                  // au-delà de cette distance, le grésillement reste au minimum

  // ----- Le son -----
  // Le fond continu, en boucle avec un fondu enchaîné. Sonifications NASA dans sons/ (voir sons/LISEZMOI.txt) :
  //   "sons/westerlund2.m4a"     cordes et cloches, doux et féerique   → volume 0.14
  //   "sons/tourbillon-m51.m4a"  gamme mineure, bourdon grave          → volume 0.08
  //   "sons/oeil-de-chat.m4a"    bourdonnement lisse, très calme       → volume 0.09
  //   "sons/orion.mp3"           l'ancien fond                         → volume 0.2
  // (volumes calculés pour que les 4 sonnent aussi fort ; assez bas pour que le grésillement ressorte)
  fond: {
    fichier: "sons/westerlund2.m4a",
    volume: 0.14,
    fondu: 3,                  // secondes de fondu enchaîné quand le fichier reboucle
  },

  // Le grésillement : chaque réglage va de [loin, proche].
  gresillement: {
    volume: [0.03, 1.0],                 // plus fort en approchant (loin : à peine audible)
    craquementsParSeconde: [1, 90],      // plus rapide en approchant (loin : 1 crac par seconde)
    aigu: [350, 4500],                   // Hz : le son « radio » monte vers l'aigu en approchant (sourd → sifflant)
    souffle: [0.004, 0.18],              // le souffle continu sous les craquements (loin : presque rien)
  },

  // Comment le son monte entre [loin] et [proche] :
  //   1 = régulièrement (on entend la différence dès qu'on bouge) ;
  //   2 ou 3 = peu de changement de loin, beaucoup tout près (plus de suspense, mais plus dur à suivre)
  courbe: 1.3,

  // Le son de validation quand le signal est capté : 3 bips de télémétrie, puis un accord « spatial » qui s'ouvre
  // (sons purs avec écho, fabriqués par la page). Le grésillement s'efface : la radio est « accordée ».
  validation: {
    volume: 0.6,
    couperGresillement: true,  // false = le grésillement reste au maximum pendant et après la validation
  },

  // ----- Pour l'équipe -----
  // Touche R : nouvelle partie (nouvelle cible).  Touche D : affiche/cache la carte (position, cible, périmètre).
  carteVisible: false,

  // ----- Le viseur (repère principal, au centre) et la flèche, en particules lumineuses -----
  // Avant la 1re flèche : cercle entier qui tourne et flotte. Au 1er appui il se coupe en 2 demi-cercles « (  ) ».
  // L'écart est proportionnel à la distance qui reste jusqu'au signal (0 = dans le signal, ecartMax = au point
  // le plus loin de la zone, marqué par 2 arcs pâles). Signal capté : les 2 moitiés se rattachent, tout passe au vert.
  viseur: {
    visible: true,             // false = pas de cercle (la flèche reste)
    rayon: 110,                // rayon du cercle, en pixels
    ecartMax: 380,             // écart de chaque moitié au plus loin (px ; réduit tout seul si l'écran est étroit)
    duree: 1.8,                // secondes pour s'ouvrir ou se refermer (départ et arrivée en douceur)
    rebond: 0.6,               // 1 = arrive sans rebondir ; plus petit = plus de rebond (0.4 = élastique)
    rotation: 0.25,            // vitesse de rotation du cercle fermé (radians par seconde)
    particules: 340,           // nombre de points qui forment le cercle
    couleur: "#e6f4ff",        // blanc légèrement bleuté
    couleurCapte: "#7ee081",   // vert quand le signal est capté (cercle et flèche)
    limite: { points: 46, opacite: 0.22 },   // les 2 arcs pâles de la limite (points par arc, transparence)
    fleche: {                  // la flèche au centre : tourne vers la direction du déplacement
      visible: true,
      largeur: 22, hauteur: 28,  // en pixels
      particules: 110,           // points qui remplissent le triangle
    },
  },

  // ----- La jauge du signal (à gauche) -----
  // Des barres empilées dans un cadre : 0 % en bas, 100 % en haut. Tout en gris transparent avant la 1re flèche.
  // Ensuite les barres sous le niveau atteint restent allumées (fixes), et les quelques barres autour
  // du niveau s'allument et s'éteignent à chaque craquement du grésillement (lent de loin, très rapide tout près).
  jauge: {
    visible: true,
    cases: 24,
    couleurs: ["#2ecc40", "#f5a623", "#e8322b"],  // 0 % → 50 % → 100 % (vert → jaune orangé → rouge)
    eteinte: "rgba(255, 255, 255, 0.14)",         // gris transparent : barres éteintes ET cadre autour
    clignotantes: [2, 5],                         // nombre de barres qui clignotent autour du niveau (selon le craquement)
  },
};
