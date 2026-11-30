import raw from "@/data/catalog.json";

export type SoldBy = "unit" | "weight" | "amount";

export interface Item {
  id: string;
  name_en: string;
  short: string;
  name_hi: string;
  say_hi: string;
  price: number;
  sold_by: SoldBy;
  unit: string;
  aliases: string[];
  keyterms?: string[]; // spelling hints sent to speech-to-text
  learned?: boolean;
}

/** Short names used in bill titles ("Milk, Maggi") and spoken replies. */
const SHORT: Record<string, [string, string]> = {
  // id: [english short, hindi romanised]
  milk_500ml: ["Milk", "doodh"],
  curd_500g: ["Curd", "dahi"],
  maggi: ["Maggi", "Maggi"],
  sugar: ["Sugar", "cheeni"],
  rice: ["Rice", "chawal"],
  toor_dal: ["Dal", "dal"],
  atta: ["Atta", "atta"],
  rava: ["Rava", "sooji"],
  salt: ["Salt", "namak"],
  oil_sunflower: ["Oil", "tel"],
  tea_powder: ["Tea", "chai patti"],
  coffee_powder: ["Coffee", "coffee"],
  coriander: ["Coriander", "dhaniya"],
  curry_leaves: ["Curry leaves", "kadi patta"],
  onion: ["Onion", "pyaaz"],
  tomato: ["Tomato", "tamatar"],
  potato: ["Potato", "aloo"],
  green_chilli: ["Chilli", "mirchi"],
  ginger: ["Ginger", "adrak"],
  garlic: ["Garlic", "lehsun"],
  eggs: ["Eggs", "ande"],
  bread: ["Bread", "bread"],
  biscuit_parleg: ["Parle-G", "Parle-G"],
  kurkure: ["Kurkure", "Kurkure"],
  cool_drink: ["Cool drink", "cold drink"],
  soap: ["Soap", "sabun"],
  detergent: ["Detergent", "surf"],
  toothpaste: ["Toothpaste", "paste"],
  shampoo_sachet: ["Shampoo", "shampoo"],
  banana: ["Banana", "kela"],
  turmeric: ["Turmeric", "haldi"],
  chilli_powder: ["Chilli powder", "mirch"],
  mustard: ["Mustard", "rai"],
  ghee: ["Ghee", "ghee"],
  honey_250g: ["Honey", "shahad"],
  matchbox: ["Matchbox", "maachis"],
  agarbatti: ["Agarbatti", "agarbatti"],
};

/** Names that keep their capital letter mid-title ("Milk, Maggi" not "Milk, maggi"). */
export const BRANDS = new Set(["Maggi", "Parle-G", "Kurkure"]);

type RawItem = {
  id: string;
  name_en: string;
  name_hi: string;
  price_inr: number;
  sold_by: SoldBy;
  unit: string;
  aliases: string[];
  keyterms?: string[];
};

export const SEED_ITEMS: Item[] = (raw.items as RawItem[]).map((r) => {
  const s = SHORT[r.id] ?? [r.name_en, r.name_en.toLowerCase()];
  return {
    id: r.id,
    name_en: r.name_en,
    short: s[0],
    name_hi: r.name_hi.replace(/ \d.*$/, ""),
    say_hi: s[1],
    price: r.price_inr,
    sold_by: r.sold_by,
    unit: r.unit,
    aliases: r.aliases,
    keyterms: r.keyterms,
  };
});
