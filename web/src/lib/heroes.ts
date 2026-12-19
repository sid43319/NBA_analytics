// Landing-page cover photos, downloaded from Wikimedia Commons (see public/hero/credits.json).
export type Hero = {
  key: string;
  playerId: number;
  name: string;
  src: string;
  author: string;
  license: string;
  fileUrl: string;
  focus: string; // object-position, keeps the face in frame
  accent: string;
};

export const HEROES: Hero[] = [
  {
    key: "duncan",
    playerId: 1495,
    name: "Tim Duncan",
    src: "/hero/duncan.jpg",
    author: "Keith Allison",
    license: "CC BY-SA 2.0",
    fileUrl: "https://commons.wikimedia.org/wiki/File:Tim_duncan_vs_wizards_2009_cropped.jpg",
    focus: "50% 12%",
    accent: "#C4CED4",
  },
  {
    key: "shaq",
    playerId: 406,
    name: "Shaquille O'Neal",
    src: "/hero/shaq.jpg",
    author: "Bigmoe797",
    license: "CC BY-SA 4.0",
    fileUrl: "https://commons.wikimedia.org/wiki/File:Shaq1_2000finals3.tif",
    focus: "50% 8%",
    accent: "#FDB927",
  },
  {
    key: "lebron",
    playerId: 2544,
    name: "LeBron James",
    src: "/hero/lebron.jpg",
    author: "Keith Allison",
    license: "CC BY-SA 2.0",
    fileUrl: "https://commons.wikimedia.org/wiki/File:LeBron_James_Cavaliers_at_Wizards_11-21-2014.jpg",
    focus: "50% 20%",
    accent: "#FDBB30",
  },
  {
    key: "curry",
    playerId: 201939,
    name: "Stephen Curry",
    src: "/hero/curry.jpg",
    author: "Keith Allison",
    license: "CC BY-SA 2.0",
    fileUrl: "https://commons.wikimedia.org/wiki/File:Stephen_Curry_shooting.jpg",
    focus: "50% 22%",
    accent: "#FFC72C",
  },
  {
    key: "durant",
    playerId: 201142,
    name: "Kevin Durant",
    src: "/hero/durant.jpg",
    author: "Keith Allison",
    license: "CC BY-SA 2.0",
    fileUrl: "https://commons.wikimedia.org/wiki/File:Kevin_Durant_dunk.jpg",
    focus: "50% 25%",
    accent: "#007AC1",
  },
];
