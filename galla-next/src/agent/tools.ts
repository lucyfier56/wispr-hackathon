/**
 * Tool schemas for Galla's agent. These have NO execute function on purpose:
 * the server only runs the model. Every tool call is streamed to the browser,
 * which executes it against IndexedDB (see src/agent/runtime.ts) and sends the
 * result back with addToolOutput.
 */
import { tool } from "ai";
import { z } from "zod";

const itemInput = z.object({
  item_id: z.string().optional().describe("Catalog item id, e.g. milk_500ml. Omit if the item is not in the catalog."),
  heard: z.string().optional().describe("The word as heard. Required for unknown items and for unsure items."),
  qty: z.number().optional().describe("Quantity in the item's own unit: packs/pieces, or kg for weight items (half kilo = 0.5). Default 1."),
  amount_inr: z.number().optional().describe("For rupee orders like 'bees rupaye ka dhaniya' (₹20 worth)."),
  unsure: z.boolean().optional().describe("True when you are not confident which catalog item was meant (e.g. heard 'Mangi', probably maggi)."),
});

export const gallaTools = {
  add_items: tool({
    description:
      "Add items a customer ordered. bill: an open bill id to add to, 'new' to open a new bill for a new customer, or 'loose' when you cannot tell whose order it is.",
    inputSchema: z.object({
      bill: z.string(),
      items: z.array(itemInput).min(1),
    }),
  }),
  confirm_lines: tool({
    description:
      "The shopkeeper repeated an order back (e.g. 'Haan, do doodh, ek Maggi'), or confirmed an unsure item. Marks lines confirmed. Never add them again.",
    inputSchema: z.object({
      bill_id: z.string(),
      line_ids: z.array(z.string()).optional().describe("Lines to confirm; omit to confirm all lines on the bill."),
    }),
  }),
  update_line: tool({
    description:
      "Change a line: a corrected quantity ('nahi, teen doodh' → qty 3), a rupee amount, or the right catalog item for an unsure line.",
    inputSchema: z.object({
      bill_id: z.string(),
      line_id: z.string(),
      qty: z.number().optional(),
      amount_inr: z.number().optional(),
      item_id: z.string().optional(),
    }),
  }),
  remove_line: tool({
    description: "Remove an item the customer no longer wants ('Maggi hatao', 'dal nahi chahiye').",
    inputSchema: z.object({ bill_id: z.string(), line_id: z.string() }),
  }),
  teach_item: tool({
    description:
      "The shopkeeper said a price for an item that isn't in the catalog ('Xylo, tees rupaye' = ₹30). Adds it to the shop's items and prices the waiting line.",
    inputSchema: z.object({
      name: z.string(),
      price: z.number().describe("Price per pack/piece, or per kg if sold by weight"),
      sold_by: z.enum(["unit", "weight"]).optional(),
      bill_id: z.string().optional(),
      line_id: z.string().optional(),
    }),
  }),
  close_bill: tool({
    description:
      "Close a bill when the shopkeeper says how it was paid: cash ('cash mila', 'sau ka note diya' → cash_given 100), UPI ('UPI aa gaya', 'PhonePe kar diya'), khata/credit ('Ravi bhaiya ke khaate mein likh do' → khata_name 'Ravi bhaiya'), or cancel ('doodh wala bill cancel'). Use the bill named by its items if one is named, else the FOCUSED bill.",
    inputSchema: z.object({
      bill_id: z.string(),
      method: z.enum(["cash", "upi", "khata", "cancel"]),
      cash_given: z.number().optional().describe("Note the customer handed over, to work out change"),
      khata_name: z.string().optional().describe("Customer name with honorific as said, e.g. 'Ravi bhaiya', 'Sunita didi'"),
    }),
  }),
  undo_close: tool({
    description: "Reopen the bill that was just closed by mistake ('nahi, galat ho gaya', 'wrong bill').",
    inputSchema: z.object({ bill_id: z.string() }),
  }),
  assign_loose: tool({
    description: "Give a loose item to a bill ('Maggi wale ka' → the bill with Maggi). bill_id 'new' for a new customer ('naya').",
    inputSchema: z.object({ loose_id: z.string(), bill_id: z.string() }),
  }),
  discard_loose: tool({
    description: "Nobody wants the loose item ('kisi ka nahi').",
    inputSchema: z.object({ loose_id: z.string() }),
  }),
  resolve_payment: tool({
    description:
      "Answer which bill a waiting UPI payment is for ('ande wala' → the bill with eggs). Omit bill_id to leave it to check later.",
    inputSchema: z.object({ payment_id: z.string(), bill_id: z.string().optional() }),
  }),
  record_repayment: tool({
    description: "A khata customer paid money back ('Meena didi ne sau diye' → ₹100).",
    inputSchema: z.object({
      name: z.string(),
      amount: z.number(),
      method: z.enum(["cash", "upi"]).optional(),
      payment_id: z.string().optional().describe("If this explains a waiting UPI payment"),
    }),
  }),
  answer_today: tool({
    description: "The shopkeeper asked for today's total or sales ('aaj ka total?', 'aaj kitna hua?').",
    inputSchema: z.object({}),
  }),
  answer_balance: tool({
    description: "The shopkeeper asked how much a khata customer owes ('Ravi bhaiya ka kitna baaki?').",
    inputSchema: z.object({ name: z.string() }),
  }),
  answer_item: tool({
    description:
      "Someone asked the price of an item ('Maggi kitne ka hai?') or whether the shop has it ('aapke paas paneer hai?', 'X milega?'). Never add it to a bill for that.",
    inputSchema: z.object({
      item_id: z.string().optional().describe("Catalog item id, if it is in the catalog"),
      heard: z.string().describe("The item as said"),
      ask: z.enum(["price", "stock"]),
    }),
  }),
  ignore: tool({
    description: "Talk that is not an order, payment, correction or question for Galla: TV, chit-chat, greetings.",
    inputSchema: z.object({ reason: z.string().describe("A few words, e.g. 'TV in the background'") }),
  }),
};

/** Tools whose output the model needs to see before it can continue. */
export const READ_TOOLS = new Set<string>([]);
