

import { GoogleGenAI, GenerateContentResponse } from "@google/genai";
import { CropInfoRequest, OptimalConditions, DataInsightRequest, CropRecommendation, LanguageCode, SoilMoistureStatusType, GeneralSensorStatus } from '../types'; // Added LanguageCode

// Assuming translations for prompts are managed by the calling component or a translation service
// For simplicity, we'll append a language instruction directly here.
// A more robust solution might involve passing fully translated prompts or using a dedicated i18n library for prompt construction.

const API_KEY = process.env.API_KEY;

if (!API_KEY) {
  console.warn("API_KEY for Google AI is not set. AI features (Gemini, Imagen) will not work. Ensure the API_KEY environment variable is correctly configured.");
}

// vertexai: true = Vertex AI express mode. The current API key is bound to
// a service account and restricted to the Agent Platform API, so requests
// must go to aiplatform.googleapis.com rather than the Gemini Developer API.
const ai = API_KEY ? new GoogleGenAI({ apiKey: API_KEY, vertexai: true }) : null;
const TEXT_MODEL = 'gemini-2.5-flash';

// Flash-class models tried in order. Hardcoded single model names have broken
// this app twice (a retired version, then a nonexistent one), and Google load-
// sheds individual models with 503s — so each request falls through to the
// next candidate on availability-style failures. All three verified against
// this project's key on 2026-08-20.
// Both candidates verified on Vertex express with this key (2026-09-03).
// '-latest' aliases exist only on the Developer API, so none here.
const TEXT_MODEL_CANDIDATES = [TEXT_MODEL, 'gemini-3.1-flash-lite'];

const isAvailabilityError = (msg: string): boolean =>
  /(404|429|503|NOT_FOUND|UNAVAILABLE|RESOURCE_EXHAUSTED)|overloaded|high demand/i.test(msg);

const generateTextWithFallback = async (
  params: Record<string, unknown>,
): Promise<GenerateContentResponse> => {
  if (!ai) throw new Error('Google AI client not initialised (missing API key)');
  let lastError: unknown;
  for (const model of TEXT_MODEL_CANDIDATES) {
    try {
      return await ai.models.generateContent({ model, ...params } as never);
    } catch (error) {
      lastError = error;
      const msg = error instanceof Error ? error.message : String(error);
      if (isAvailabilityError(msg)) {
        console.warn(`Gemini model '${model}' unavailable, trying next candidate...`);
        continue;
      }
      throw error;
    }
  }
  throw lastError;
};
// Image generation: primary path is the Gemini image model available on
// Vertex express with the main key (verified 2026-09-03; the classic Imagen
// predict models 404 in this key's region). The Developer-API key below is a
// secondary path that activates only if the project's prepaid credits are
// topped up in AI Studio.
const VERTEX_IMAGE_MODEL = 'gemini-3.1-flash-lite-image';
const IMAGE_API_KEY = process.env.GEMINI_IMAGE_API_KEY;
const imageAi = IMAGE_API_KEY ? new GoogleGenAI({ apiKey: IMAGE_API_KEY }) : null;
const IMAGE_MODEL_CANDIDATES = ['imagen-3.0-fast-generate-001', 'imagen-3.0-generate-002'];

// Helper to get language instruction string
const getLanguageInstruction = (lang: LanguageCode, t: (key: string) => string): string => {
  return t(`gemini.languageInstruction.${lang}`);
};

const parseJsonFromText = <T,>(text: string): T | null => {
  let jsonStr = text.trim();
  const fenceRegex = /^```(\w*)?\s*\n?(.*?)\n?\s*```$/s;
  const match = jsonStr.match(fenceRegex);
  if (match && match[2]) {
    jsonStr = match[2].trim();
  }
  if (!jsonStr) { // Handle empty string case after potential stripping
    return null;
  }
  try {
    return JSON.parse(jsonStr) as T;
  } catch (e) {
    console.error("Failed to parse JSON response:", e, "Raw text:", text);
    return null; 
  }
};

const getDetailedErrorMessage = (error: unknown): string => {
    let detail = "An unknown error occurred.";
    const apiError = error as any; // Cast to any to check for nested properties

    if (apiError && apiError.error && typeof apiError.error.message === 'string') {
        detail = apiError.error.message; // Specifically captures the {error: {message: "..."}} structure
    } else if (error instanceof Error) {
        detail = error.message;
    } else if (typeof error === 'object' && error !== null && typeof (error as any).message === 'string') {
        detail = (error as any).message; // Catches errors that are objects with a direct 'message' property
    } else if (typeof error === 'string') {
        detail = error;
    }
    return detail;
};

export const getCropOptimalConditions = async (
    request: CropInfoRequest, 
    lang: LanguageCode,
    t: (key: string, replacements?: Record<string, string | number>) => string // Pass translation function
  ): Promise<OptimalConditions | string | null> => {
  if (!ai) return t('gemini.common.error.apiKeyMissing');

  const languageInstruction = getLanguageInstruction(lang, t);
  
  const basePrompt = t('gemini.cropOptimalConditions.prompt', { cropName: request.cropName || '' });
  const fullPrompt = `${basePrompt}${languageInstruction}`;

  try {
    const response: GenerateContentResponse = await generateTextWithFallback({
      contents: fullPrompt,
      config: {
        responseMimeType: "application/json",
      }
    });
    
    const textResponse = response.text || '';
    const parsedJson = parseJsonFromText<OptimalConditions>(textResponse);

    if (parsedJson) {
      return parsedJson;
    } else {
      return t('gemini.common.error.parseError', { rawResponse: textResponse || '' });
    }

  } catch (error) {
    console.error("Error fetching crop optimal conditions from Gemini:", error);
    const detail = getDetailedErrorMessage(error);
    return `${t('gemini.common.error.fetchError')} Details: ${detail}`;
  }
};


export const generateDataInsights = async (
    request: DataInsightRequest,
    lang: LanguageCode,
    t: (key: string, replacements?: Record<string, string | number>) => string
  ): Promise<string | null> => {
  if (!ai) return t('gemini.common.error.apiKeyMissing');
  
  const yieldDataString = request.yieldData.map(d => `${d.name}: ${d.value} kg`).join(', ');
  const moistureDataString = request.moistureData.map(d => `${d.name}: ${d.value}`).join(', ');
  let pestDataString = "";
  if (request.pestData && request.pestData.length > 0) {
    pestDataString = "Pest loss (share of the possible harvest): " + request.pestData.map(d => `${d.month}: ${d.incidenceRate}%`).join(', ');
  }
  
  const languageInstruction = getLanguageInstruction(lang, t);
  const basePrompt = t('gemini.dataInsights.prompt', {
    yieldDataString: yieldDataString || '',
    moistureDataString: moistureDataString || '',
    pestDataString: pestDataString ? `- ${pestDataString}` : ''
  });
  const fullPrompt = `${basePrompt}${languageInstruction}`;


  try {
    const response: GenerateContentResponse = await generateTextWithFallback({
      contents: fullPrompt,
    });
    return response.text || null;
  } catch (error) {
    console.error("Error generating data insights from Gemini:", error);
    const detail = getDetailedErrorMessage(error);
    return `${t('gemini.common.error.fetchError')} Details: ${detail}`;
  }
};


export const getFarmingAdvice = async (
    cropName: string, 
    currentConditions: {temp: number, moistureStatusKey: SoilMoistureStatusType | GeneralSensorStatus }, // Changed moisture to moistureStatusKey, removed pH
    lang: LanguageCode,
    t: (key: string, replacements?: Record<string, string | number>) => string
  ): Promise<string | null> => {
  if (!ai) return t('gemini.common.error.apiKeyMissing');

  const languageInstruction = getLanguageInstruction(lang, t);
  const basePrompt = t('gemini.farmingAdvice.prompt', { // This key's content in locale files will be updated
    cropName: cropName || '',
    temp: String(currentConditions.temp || 0),
    moistureStatusKey: currentConditions.moistureStatusKey || '' // Pass the status key
  });
  const fullPrompt = `${basePrompt}${languageInstruction}`;
  
  try {
    const response: GenerateContentResponse = await generateTextWithFallback({
      contents: fullPrompt, 
    });
    return response.text || null;
  } catch (error) {
    console.error("Error getting farming advice:", error);
    const detail = getDetailedErrorMessage(error);
    return `${t('gemini.common.error.fetchError')} Details: ${detail}`;
  }
};

// --- Plain-language explanation of the on-device ML outputs ---
// Step 4 of the inference workflow: the ONNX models make every forecast and
// the sensor-health decision; Gemini only explains those validated outputs.
export interface MlExplanationInput {
  forecasts: { target: string; horizon: string; value: number; current: number | null }[];
  fault: { score: number; threshold: number; isFault: boolean; worstChannel: string } | null;
  dataThrough: string | null;
}

const ML_TARGET_NAMES: Record<string, string> = {
  air_temp_c: 'Air temperature inside the sensor enclosure (°C)',
  humidity_percent: 'Relative humidity inside the sensor enclosure (%)',
};

export const explainMlInsights = async (
  input: MlExplanationInput,
  lang: LanguageCode,
  t: (key: string, replacements?: Record<string, string | number>) => string
): Promise<string | null> => {
  if (!ai) return t('gemini.common.error.apiKeyMissing');

  const fmt = (v: number | null | undefined): string =>
    v == null || !Number.isFinite(v) ? 'n/a' : v.toFixed(1);
  const forecastLines = Object.keys(ML_TARGET_NAMES).flatMap((target) => {
    const rows = input.forecasts.filter((f) => f.target === target);
    if (rows.length === 0) return [];
    const ahead = ['1h', '6h', '24h']
      .map((h) => `in ${h}: ${fmt(rows.find((r) => r.horizon === h)?.value)}`)
      .join('; ');
    return [`- ${ML_TARGET_NAMES[target]}: now ${fmt(rows[0].current)}; ${ahead}`];
  });
  if (forecastLines.length === 0 && !input.fault) return null;

  const errorText = input.fault
    ? `reconstruction error ${input.fault.score.toFixed(3)} vs threshold ${input.fault.threshold.toFixed(3)}`
    : '';
  const healthLine = !input.fault
    ? '- Sensor-health check: not available.'
    : input.fault.isFault
      ? `- Sensor-health check (autoencoder) on the newest reading: POSSIBLE FAULT, largest deviation on the "${input.fault.worstChannel}" channel (${errorText}).`
      : `- Sensor-health check (autoencoder) on the newest reading: all channels within learned normal behaviour (${errorText}).`;

  const prompt = [
    'You help a smallholder farmer who grows leafy vegetables (Amaranthus and Kangkong) in Payagala, Sri Lanka.',
    'Explain the outputs of our on-device machine-learning models below in plain, simple language.',
    'Rules:',
    '- Use only the numbers given below. Do not invent other numbers, forecasts or diagnoses.',
    '- The values are measured inside the sensor enclosure, which heats up in the sun, so daytime readings are higher than the open-field air.',
    '- The 1-hour forecast is the most useful one. The 6-hour and 24-hour values are rough guides, about as good as "same time yesterday".',
    '- If the sensor-health check reports a possible fault, say that this sensor should be checked before its readings are trusted.',
    '- Answer in 3 to 5 short bullet points, with at most two practical suggestions.',
    '',
    `Model outputs (data through ${input.dataThrough ?? 'unknown'}):`,
    ...forecastLines,
    healthLine,
  ].join('\n');

  // English needs no instruction (and t() would return the key for an empty value).
  const languageInstruction = lang === 'en' ? '' : `\n${getLanguageInstruction(lang, t)}`;
  try {
    const response: GenerateContentResponse = await generateTextWithFallback({
      contents: `${prompt}${languageInstruction}`,
    });
    return response.text || null;
  } catch (error) {
    console.error("Error explaining ML insights:", error);
    const detail = getDetailedErrorMessage(error);
    return `${t('gemini.common.error.fetchError')} Details: ${detail}`;
  }
};

export const getAICropRecommendations = async (
    conditions: { temperature: number; moisture: number; ph: number },
    lang: LanguageCode,
    t: (key: string, replacements?: Record<string, string | number>) => string
  ): Promise<CropRecommendation[] | string | null> => {
  if (!ai) return t('gemini.common.error.apiKeyMissing');

  const languageInstruction = getLanguageInstruction(lang, t);
  const basePrompt = t('gemini.aiCropRecommendations.prompt', {
      temperature: String(conditions.temperature || 0),
      moisture: String(conditions.moisture || 0),
      ph: String(conditions.ph || 0)
  });
  const fullPrompt = `${basePrompt}${languageInstruction}`;

  try {
    const response: GenerateContentResponse = await generateTextWithFallback({
      contents: fullPrompt,
      config: {
        responseMimeType: "application/json",
      }
    });
    
    const textResponse = response.text || '';
    // Parse as unknown to perform detailed runtime checks
    const parsedJson = parseJsonFromText<unknown>(textResponse);

    if (parsedJson) {
      // Scenario 1: It's an array of CropRecommendation objects
      if (Array.isArray(parsedJson)) {
        if (parsedJson.every(item => 
            item && typeof item === 'object' && 
            'cropName' in item && typeof (item as any).cropName === 'string' &&
            'reason' in item && typeof (item as any).reason === 'string' &&
            'estimatedGrowingPeriod' in item && typeof (item as any).estimatedGrowingPeriod === 'string')) {
          return parsedJson as CropRecommendation[];
        } else {
          console.error("Parsed JSON array elements do not match CropRecommendation structure or type:", parsedJson);
          return t('gemini.common.error.parseError', { rawResponse: textResponse || 'Empty response' });
        }
      } 
      // Scenario 2: It's a single CropRecommendation object
      else if (typeof parsedJson === 'object' && parsedJson !== null && 
               'cropName' in parsedJson && typeof (parsedJson as any).cropName === 'string' &&
               'reason' in parsedJson && typeof (parsedJson as any).reason === 'string' &&
               'estimatedGrowingPeriod' in parsedJson && typeof (parsedJson as any).estimatedGrowingPeriod === 'string') {
        return [parsedJson as CropRecommendation]; // Wrap the single object in an array
      } 
      // Scenario 3: It's something else (not a valid response format)
      else {
        console.error("Parsed JSON is not a valid CropRecommendation array or single object:", parsedJson);
        return t('gemini.common.error.parseError', { rawResponse: textResponse || 'Invalid format' });
      }
    } else {
      // parseJsonFromText returned null (JSON parsing failed or empty/invalid raw response)
      return t('gemini.common.error.parseError', { rawResponse: textResponse || 'Parse failed' });
    }

  } catch (error) {
    console.error("Error fetching AI crop recommendations from Gemini:", error);
    const detail = getDetailedErrorMessage(error);
    return `${t('gemini.common.error.fetchError')} Details: ${detail}`;
  }
};

export const generateCropImage = async (
    cropName: string,
    t: (key: string, replacements?: Record<string, string | number>) => string
  ): Promise<string> => { // Returns dataURI string on success, or error message string on failure
  if (!ai && !imageAi) {
    console.warn("Imagen API not initialized. API_KEY missing or invalid for image generation services.");
    return t('gemini.common.error.apiKeyMissing.image');
  }

  const prompt = t('gemini.generateCropImage.prompt', { cropName: cropName || '' });

  try {
    // Primary: Gemini image model on Vertex (same key as text generation)
    if (ai) {
      try {
        const r = await ai.models.generateContent({
          model: VERTEX_IMAGE_MODEL,
          contents: prompt,
        });
        const parts = r.candidates?.[0]?.content?.parts ?? [];
        const img = parts.find((part) => part.inlineData?.data);
        if (img?.inlineData?.data) {
          return `data:${img.inlineData.mimeType ?? 'image/jpeg'};base64,${img.inlineData.data}`;
        }
        console.warn(`No inline image in ${VERTEX_IMAGE_MODEL} response, trying Imagen fallback...`);
      } catch (err) {
        console.warn(`${VERTEX_IMAGE_MODEL} failed, trying Imagen fallback...`, err);
      }
    }

    // Secondary: Imagen via the Developer-API key (needs prepaid credits)
    let response = null;
    let lastError: unknown = null;
    for (const model of IMAGE_MODEL_CANDIDATES) {
      try {
        response = await (imageAi ?? ai).models.generateImages({
          model,
          prompt: prompt,
          config: { numberOfImages: 1, outputMimeType: 'image/jpeg' },
        });
        break;
      } catch (err) {
        lastError = err;
        console.warn(`Image model '${model}' failed, trying next candidate...`);
      }
    }
    if (!response) throw lastError;

    if (response.generatedImages && response.generatedImages.length > 0 && response.generatedImages[0].image?.imageBytes) {
      const base64ImageBytes = response.generatedImages[0].image.imageBytes;
      return `data:image/jpeg;base64,${base64ImageBytes}`;
    }
    console.warn(`No image bytes found in Imagen response for '${cropName}'. This could be due to the prompt or model limitations. Response:`, response);
    return t('gemini.generateCropImage.error.noImageBytes', { cropName });
  } catch (error) {
    console.error(`Error generating image for '${cropName}' using Imagen. Raw error:`, error);
    const detail = getDetailedErrorMessage(error);
    return t('gemini.generateCropImage.error.apiError', { error: detail });
  }
};

// Real facts for the help chatbot, so that it does not invent features or accuracy
// figures. The numbers come from README.md and ml_pipeline/RESULTS.md.
const HELP_DESK_FACTS = [
  'Facts about this app. Never contradict them:',
  '- Models that run in the browser forecast air temperature and humidity 1, 6 and 24 hours ahead. Another model checks the newest sensor reading for faults.',
  '- Measured in our field tests, 1 hour ahead: average error 1.53 °C for temperature and 3.76 percentage points for humidity. At 6 and 24 hours there was no clear gain over "the same as yesterday at this time". There are no other accuracy figures for the forecasts.',
  '- The copies of the models in this app were trained again on the field data and were not tested again.',
  '- The app has no yield prediction. The plant disease check and your own answers come from Google Gemini and were not evaluated.',
  '- The crop, planting and harvest advice comes from fixed rules based on published farming guides.',
  '- Alerts appear in the app and as browser notifications. The app does not send SMS or e-mail alerts and does not control irrigation.',
  '- The soil moisture and NPK sensors were not calibrated in a laboratory, so their values only show trends.',
  'If you are asked for any other accuracy or confidence figure, say that it was not measured. If you do not know whether the app has a feature, say so instead of guessing.',
].join('\n');

export const getSmartHelpDeskResponse = async (
    question: string,
    lang: LanguageCode,
    t: (key: string, replacements?: Record<string, string | number>) => string
  ): Promise<string | null> => {
  if (!ai) return t('gemini.common.error.apiKeyMissing');

  const languageInstruction = getLanguageInstruction(lang, t);
  const basePrompt = t('gemini.smartHelpDesk.prompt', { question: question || '' });
  const fullPrompt = `${basePrompt}\n\n${HELP_DESK_FACTS}\n\n${languageInstruction}`;

  try {
    const response: GenerateContentResponse = await generateTextWithFallback({
      contents: fullPrompt,
    });
    return response.text || null;
  } catch (error) {
    console.error("Error getting smart help desk response:", error);
    const detail = getDetailedErrorMessage(error);
    return `${t('gemini.common.error.fetchError')} Details: ${detail}`;
  }
};

export const getContextualHelpResponse = async (
    elementName: string,
    elementDescription: string,
    category: string,
    contextData: any,
    lang: LanguageCode,
    t: (key: string, replacements?: Record<string, string | number>) => string
  ): Promise<string | null> => {
  if (!ai) return t('gemini.common.error.apiKeyMissing');

  const languageInstruction = getLanguageInstruction(lang, t);
  
  // Create a context-aware prompt based on the element type
  let contextualPrompt = '';
  
  switch (category) {
    case 'sensor':
      contextualPrompt = `You are a friendly agricultural expert. A user needs help understanding a sensor reading on their smart agriculture dashboard. 
      They have clicked on "${elementName}" which is ${elementDescription}. 
      ${contextData ? `Current data: ${JSON.stringify(contextData)}` : ''}
      
      Please provide a clear, educational explanation of:
      1. What this sensor measures and why it's important for farming
      2. How to interpret the current readings
      3. What actions they might take based on these readings
      4. Any relevant farming tips or best practices
      
      Keep your response conversational and practical for farmers.`;
      break;
      
    case 'chart':
      contextualPrompt = `You are a friendly agricultural expert. A user needs help understanding a chart on their smart agriculture dashboard. 
      They have clicked on "${elementName}" which shows ${elementDescription}. 
      ${contextData ? `Chart data context: ${JSON.stringify(contextData)}` : ''}
      
      Please provide a clear explanation of:
      1. What this chart represents and why it's useful
      2. How to read and interpret the data trends
      3. What patterns or changes they should watch for
      4. How this information can help with farming decisions
      
      Keep your response practical and easy to understand.`;
      break;
      
    case 'card':
      contextualPrompt = `You are a friendly agricultural expert. A user needs help understanding a data card on their smart agriculture dashboard. 
      They have clicked on "${elementName}" which displays ${elementDescription}. 
      ${contextData ? `Card data: ${JSON.stringify(contextData)}` : ''}
      
      Please provide a helpful explanation of:
      1. What this metric represents and its significance
      2. How to interpret the current value or status
      3. What actions they might consider based on this information
      4. How this connects to overall farm management
      
      Keep your response friendly and actionable.`;
      break;
      
    case 'widget':
      contextualPrompt = `You are a friendly agricultural expert. A user needs help understanding a widget on their smart agriculture dashboard. 
      They have clicked on "${elementName}" which is ${elementDescription}. 
      ${contextData ? `Widget context: ${JSON.stringify(contextData)}` : ''}
      
      Please provide a clear explanation of:
      1. What this widget does and its purpose
      2. How to use or interact with it effectively
      3. What benefits it provides for farm management
      4. Any tips for getting the most out of this feature
      
      Keep your response user-friendly and practical.`;
      break;
      
    default:
      contextualPrompt = `You are a friendly agricultural expert. A user needs help understanding an element on their smart agriculture dashboard. 
      They have clicked on "${elementName}" which is ${elementDescription}. 
      ${contextData ? `Context: ${JSON.stringify(contextData)}` : ''}
      
      Please provide a helpful explanation of this element and how it relates to their farming operations.
      Keep your response clear, practical, and encouraging.`;
  }

  const fullPrompt = `${contextualPrompt}${languageInstruction}`;

  try {
    const response: GenerateContentResponse = await generateTextWithFallback({
      contents: fullPrompt,
    });
    return response.text || null;
  } catch (error) {
    console.error("Error getting contextual help response:", error);
    const detail = getDetailedErrorMessage(error);
    return `${t('gemini.common.error.fetchError')} Details: ${detail}`;
  }
};

/**
 * Plant Disease Detection using Gemini 2.0 Flash Vision Model
 * Analyzes plant images to detect diseases and provide treatment recommendations
 */
export interface PlantDiseaseAnalysis {
  diseaseName: string;
  severity: 'Low' | 'Moderate' | 'High' | 'Critical';
  affectedParts: string[];
  symptoms: string[];
  causes: string[];
  treatment: {
    immediate: string[];
    longTerm: string[];
    organic: string[];
    chemical: string[];
  };
  prevention: string[];
  spreadRisk: string;
  estimatedRecoveryTime: string;
  additionalNotes: string;
}

export const analyzePlantDisease = async (
  imageFile: File,
  lang: LanguageCode = 'en',
  t: (key: string, replacements?: Record<string, string | number>) => string
): Promise<PlantDiseaseAnalysis | string> => {
  if (!ai) return t('gemini.common.error.apiKeyMissing');

  try {
    // Convert image to base64
    const imageBase64 = await new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onloadend = () => {
        const result = reader.result as string;
        // Remove data URL prefix (e.g., "data:image/jpeg;base64,")
        const base64 = result.split(',')[1];
        resolve(base64);
      };
      reader.onerror = reject;
      reader.readAsDataURL(imageFile);
    });

    const languageInstruction = getLanguageInstruction(lang, t);

    const prompt = `You are an expert agricultural pathologist specializing in plant disease diagnosis. 
Analyze this plant image carefully and provide a comprehensive disease analysis.

Instructions:
1. Identify the primary disease or health issue visible in the image
2. Assess the severity, and do not state any confidence or accuracy percentage
3. Identify specific symptoms and affected plant parts
4. Provide detailed, actionable treatment recommendations
5. Include both organic and chemical treatment options
6. Suggest preventive measures for future protection

Respond ONLY with a valid JSON object in this exact format (no markdown, no explanation):
{
  "diseaseName": "Name of the disease or 'Healthy Plant' if no disease detected",
  "severity": "Low/Moderate/High/Critical",
  "affectedParts": ["leaves", "stems", "roots"],
  "symptoms": ["yellowing leaves", "brown spots", "wilting"],
  "causes": ["fungal infection", "bacterial disease", "environmental stress"],
  "treatment": {
    "immediate": ["Remove affected leaves", "Isolate plant", "Apply fungicide"],
    "longTerm": ["Improve drainage", "Adjust watering schedule", "Nutrient management"],
    "organic": ["Neem oil spray", "Baking soda solution", "Compost tea"],
    "chemical": ["Copper-based fungicide", "Systemic bactericide", "Contact fungicide"]
  },
  "prevention": ["Proper spacing", "Good air circulation", "Regular monitoring"],
  "spreadRisk": "Low/Moderate/High - explanation",
  "estimatedRecoveryTime": "1-2 weeks with proper treatment",
  "additionalNotes": "Additional context, warnings, or recommendations"
}

${languageInstruction}

Analyze the plant image now:`;

    const response: GenerateContentResponse = await generateTextWithFallback({
      contents: [
        {
          role: 'user',
          parts: [
            { text: prompt },
            {
              inlineData: {
                mimeType: imageFile.type,
                data: imageBase64
              }
            }
          ]
        }
      ],
      config: {
        responseMimeType: "application/json",
        temperature: 0.4, // Lower temperature for more consistent disease identification
      }
    });

    const textResponse = response.text || '';
    const parsedJson = parseJsonFromText<PlantDiseaseAnalysis>(textResponse);

    if (parsedJson && parsedJson.diseaseName) {
      return parsedJson;
    } else {
      console.error("Failed to parse disease analysis response:", textResponse);
      return `Error: Unable to parse the disease analysis. Raw response: ${textResponse}`;
    }

  } catch (error) {
    console.error("Error analyzing plant disease with Gemini Vision:", error);
    const detail = getDetailedErrorMessage(error);
    return `Failed to analyze plant image: ${detail}`;
  }
};