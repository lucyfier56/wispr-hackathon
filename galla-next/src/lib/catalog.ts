import raw from "@/data/catalog.json";

export type SoldBy = "unit" | "weight" | "amount";

export interface Item {
  id: string;
  name_en: string;
  short: string;
  name_ta: string;
  name_hi: string;
  say_ta: string;
  say_hi: string;
  price: number;
  sold_by: SoldBy;
  unit: string;
  aliases: string[];
  learned?: boolean;
}

/** Short names used in bill titles ("Milk, Maggi") and spoken replies. */
const SHORT: Record<string, [string, string, string]> = {
  // id: [english short, tamil romanised, hindi romanised]
  milk_500ml: ["Milk", "paal", "doodh"],
  curd_500g: ["Curd", "thayir", "dahi"],
  maggi: ["Maggi", "Maggi", "Maggi"],
  sugar: ["Sugar", "sakkarai", "cheeni"],
  rice_ponni: ["Rice", "arisi", "chawal"],
  toor_dal: ["Dal", "paruppu", "dal"],
  atta: ["Atta", "maavu", "atta"],
  rava: ["Rava", "ravai", "sooji"],
  salt: ["Salt", "uppu", "namak"],
  oil_sunflower: ["Oil", "ennai", "tel"],
  tea_powder: ["Tea", "tea thool", "chai patti"],
  coffee_powder: ["Coffee", "kaapi", "coffee"],
  coriander: ["Coriander", "kothamalli", "dhaniya"],
  curry_leaves: ["Curry leaves", "karuveppilai", "kadi patta"],
  onion: ["Onion", "vengayam", "pyaaz"],
  tomato: ["Tomato", "thakkali", "tamatar"],
  potato: ["Potato", "urulai", "aloo"],
  green_chilli: ["Chilli", "milagai", "mirchi"],
  ginger: ["Ginger", "inji", "adrak"],
  garlic: ["Garlic", "poondu", "lehsun"],
  eggs: ["Eggs", "muttai", "ande"],
  bread: ["Bread", "bread", "bread"],
  biscuit_parleg: ["Parle-G", "Parle-G", "Parle-G"],
  kurkure: ["Kurkure", "Kurkure", "Kurkure"],
  cool_drink: ["Cool drink", "cool drink", "cold drink"],
  soap: ["Soap", "soap", "sabun"],
  detergent: ["Detergent", "surf", "surf"],
  toothpaste: ["Toothpaste", "paste", "paste"],
  shampoo_sachet: ["Shampoo", "shampoo", "shampoo"],
  banana: ["Banana", "vazhaipazham", "kela"],
  turmeric: ["Turmeric", "manjal", "haldi"],
  chilli_powder: ["Chilli powder", "milagai thool", "mirch"],
  mustard: ["Mustard", "kadugu", "rai"],
  ghee: ["Ghee", "nei", "ghee"],
  honey_250g: ["Honey", "thaen", "shahad"],
  matchbox: ["Matchbox", "theepetti", "maachis"],
  agarbatti: ["Agarbatti", "oodhubathi", "agarbatti"],
};

/** Names that keep their capital letter mid-title ("Milk, Maggi" not "Milk, maggi"). */
export const BRANDS = new Set(["Maggi", "Parle-G", "Kurkure"]);

type RawItem = {
  id: string;
  name_en: string;
  name_ta: string;
  name_hi: string;
  price_inr: number;
  sold_by: SoldBy;
  unit: string;
  aliases: string[];
};

export const SEED_ITEMS: Item[] = (raw.items as RawItem[]).map((r) => {
  const s = SHORT[r.id] ?? [r.name_en, r.name_en.toLowerCase(), r.name_en.toLowerCase()];
  return {
    id: r.id,
    name_en: r.name_en,
    short: s[0],
    name_ta: r.name_ta.replace(/ \d.*$/, ""),
    name_hi: r.name_hi.replace(/ \d.*$/, ""),
    say_ta: s[1],
    say_hi: s[2],
    price: r.price_inr,
    sold_by: r.sold_by,
    unit: r.unit,
    aliases: r.aliases,
  };
});
