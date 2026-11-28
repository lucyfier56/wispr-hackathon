import { convertToModelMessages, gateway, streamText, type UIMessage } from "ai";
import { gallaTools } from "@/agent/tools";
import { SYSTEM_PROMPT } from "@/agent/prompt";

export const maxDuration = 30;

/**
 * The only server code in Galla: model inference. The browser sends the
 * transcript event plus a snapshot of its IndexedDB state; tool calls stream
 * back and are executed in the browser.
 */
export async function POST(req: Request) {
  const { messages, state }: { messages: UIMessage[]; state?: string } = await req.json();
  if (!process.env.AI_GATEWAY_API_KEY && !process.env.VERCEL_OIDC_TOKEN) {
    return new Response("AI_GATEWAY_API_KEY is not set", { status: 500 });
  }
  const result = streamText({
    model: gateway(process.env.GALLA_MODEL || "deepseek/deepseek-v4.1-flash"),
    system: `${SYSTEM_PROMPT}\n\nCURRENT STATE OF THE SHOP (from the phone):\n${state ?? "(unknown)"}`,
    messages: await convertToModelMessages(messages),
    tools: gallaTools,
    temperature: 0,
  });
  return result.toUIMessageStreamResponse();
}
