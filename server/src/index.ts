import dotenv from "dotenv";
import path from "path";
import { fileURLToPath } from "url";
import express from "express";
import cors from "cors";
import multer from "multer";
import { Client, handle_file } from "@gradio/client";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: path.resolve(__dirname, "../.env") });
dotenv.config({ path: path.resolve(__dirname, "../../.env") });

const app = express();
const PORT = 8001;

const HF_SPACE = process.env.HF_SPACE || "vr3g/Silent-Co-driver";
const HF_TOKEN = process.env.HF_TOKEN;

const upload = multer({
  storage: multer.memoryStorage(),
});

app.use(cors());
app.use(express.json());

if (!HF_TOKEN) {
  console.error("❌ HF_TOKEN is missing from environment variables.");
  process.exit(1);
}

let clientPromise: Promise<Client> | null = null;

async function getHFClient(): Promise<Client> {
  if (!clientPromise) {
    clientPromise = Client.connect(HF_SPACE, {
      token: HF_TOKEN,
    });
  }

  return clientPromise;
}

/**
 * Health check
 */
app.get("/health", async (_req, res) => {
  try {
    await getHFClient();

    res.json({
      status: "ok",
      backend: "huggingface",
      space: HF_SPACE,
    });
  } catch (error) {
    console.error("HF connection failed:", error);

    clientPromise = null;

    res.status(503).json({
      status: "error",
      backend: "huggingface",
      message: "Unable to connect to Hugging Face Space.",
    });
  }
});

/**
 * Analyze uploaded audio
 */
app.post(
  "/analyze",
  upload.single("audio_file"),
  async (req, res) => {
    try {
      if (!req.file) {
        return res.status(400).json({
          error: "No audio file was provided.",
        });
      }

      const clipId =
        typeof req.body.clip_id === "string"
          ? req.body.clip_id
          : "";

      const driver =
        typeof req.body.driver === "string"
          ? req.body.driver
          : "";

      console.log("📥 Audio received:");
      console.log("   filename:", req.file.originalname);
      console.log("   size:", req.file.size);
      console.log("   clip_id:", clipId);
      console.log("   driver:", driver);

      const client = await getHFClient();

      /*
       * Convert the in-memory uploaded file into the format
       * expected by Gradio.
       */
      const audioFile = new File(
        [new Uint8Array(req.file.buffer)],
        req.file.originalname,
        {
          type: req.file.mimetype || "audio/mpeg",
        },
      );

      const result = await client.predict(
        "/analyze_audio_api",
        {
          audio_filepath: handle_file(audioFile),
          clip_id: clipId,
          driver,
        },
      );

      console.log("✅ HF analysis completed.");
      console.log("Result:", result.data?.[0]);

      return res.json(result.data?.[0]);
    } catch (error) {
      console.error("❌ Analysis failed:", error);

      clientPromise = null;

      return res.status(500).json({
        error: "Unable to analyze audio.",
        details:
          error instanceof Error
            ? error.message
            : String(error),
      });
    }
  },
);

app.listen(PORT, () => {
  console.log(
    `🚀 Silent Co-Driver proxy running on http://localhost:${PORT}`,
  );
});