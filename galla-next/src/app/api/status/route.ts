import { connection } from "next/server";
import { cfg, keys } from "@/lib/server-env";

/** Which parts of the pipeline have keys on this server (never the keys themselves). */
export async function GET() {
  await connection(); // read the keys at request time, not build time
  return Response.json({
    stt: !!keys.sarvam(),
    speakers: !!keys.speechmatics(),
    tts: !!keys.sarvam(),
    model: !!keys.gateway(),
    modelName: cfg.model(),
    sttModel: cfg.sarvamModel(),
  });
}
