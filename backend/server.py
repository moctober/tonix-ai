from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.responses import Response
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import asyncio
import base64
from emergentintegrations.llm.chat import LlmChat, UserMessage
from emergentintegrations.llm.openai import OpenAITextToSpeech


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")  # Ignore MongoDB's _id field
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str


# Tonix AI Models
class EnhanceRequest(BaseModel):
    text: str
    emotion: str


class EnhanceResponse(BaseModel):
    enhanced_dialogue: str
    emotion: str
    success: bool
    error: Optional[str] = None
    audio_base64: Optional[str] = None  # Base64 encoded audio


# Emotion-specific prompt templates for cartoon-style enhancement
EMOTION_PROMPTS = {
    "happy": "super cheerful, enthusiastic, with lots of exclamation marks and positive words",
    "sad": "melancholic, slow-paced, with trailing ellipses and downcast tone",
    "angry": "explosive, ALL CAPS for emphasis, aggressive punctuation!!!",
    "fear": "shaky, hesitant, lots of pauses..., nervous stuttering",
    "surprise": "sudden, dramatic, with gasps and wide-eyed reactions",
    "disgust": "repulsed, snarky, with eww sounds and rejection",
    "love": "tender, romantic, dreamy with hearts and warmth",
    "excited": "hyper-energetic, rapid-fire, bouncing with enthusiasm!!!",
    "proud": "confident, chest-puffed, self-assured tone",
    "grateful": "warm, appreciative, heartfelt with thank yous",
    "hopeful": "optimistic, forward-looking, dreamy with possibilities",
    "calm": "peaceful, slow-paced, zen-like serenity",
    "relieved": "exhaling tension, grateful sighs, weight-off-shoulders",
    "lonely": "isolated, empty, longing for connection...",
    "anxious": "worried, fast-paced, overthinking everything",
    "frustrated": "gritting teeth, short temper, almost-angry",
    "guilty": "apologetic, self-blaming, remorseful tone",
    "jealous": "envious, bitter, comparing self to others",
    "disappointed": "let down, sighing, hopes deflated",
    "embarrassed": "blushing, awkward, wanting to hide",
    "tired": "yawning, slow, dragging energy",
    "confused": "questioning everything, uncertain, head-scratching",
    "curious": "inquisitive, wonder-filled, asking questions",
    "shocked": "jaw-dropped, frozen, can't believe it!!!",
    "overwhelmed": "drowning, too much at once, spinning head",
    "nostalgic": "wistful, remembering fondly, bittersweet",
    "skeptical": "doubting, eyebrow raised, questioning validity",
    "awkward": "uncomfortable, cringe-worthy, feet-shuffling",
    "mischievous": "sneaky, playful, with a sly grin",
    "evil": "villainous, menacing, dark laughter muhaha",
    "silly": "goofy, random, playful nonsense",
    "sarcastic": "eye-rolling, mock-serious, dripping with irony",
    "bored": "flat, monotone, dragging time",
    "cool": "laid-back, confident, effortlessly smooth"
}


# Emotion-to-voice mapping for TTS
# Each emotion gets a voice + speed combination for best effect
EMOTION_VOICE_CONFIG = {
    "happy": {"voice": "shimmer", "speed": 1.2},
    "sad": {"voice": "echo", "speed": 0.85},
    "angry": {"voice": "onyx", "speed": 1.3},
    "fear": {"voice": "nova", "speed": 1.4},
    "surprise": {"voice": "nova", "speed": 1.3},
    "disgust": {"voice": "fable", "speed": 0.9},
    "love": {"voice": "shimmer", "speed": 0.95},
    "excited": {"voice": "nova", "speed": 1.4},
    "proud": {"voice": "onyx", "speed": 1.0},
    "grateful": {"voice": "shimmer", "speed": 0.95},
    "hopeful": {"voice": "coral", "speed": 1.0},
    "calm": {"voice": "echo", "speed": 0.8},
    "relieved": {"voice": "coral", "speed": 0.9},
    "lonely": {"voice": "echo", "speed": 0.85},
    "anxious": {"voice": "nova", "speed": 1.3},
    "frustrated": {"voice": "fable", "speed": 1.2},
    "guilty": {"voice": "sage", "speed": 0.9},
    "jealous": {"voice": "fable", "speed": 1.0},
    "disappointed": {"voice": "sage", "speed": 0.9},
    "embarrassed": {"voice": "coral", "speed": 1.1},
    "tired": {"voice": "echo", "speed": 0.75},
    "confused": {"voice": "alloy", "speed": 1.0},
    "curious": {"voice": "nova", "speed": 1.2},
    "shocked": {"voice": "nova", "speed": 1.4},
    "overwhelmed": {"voice": "fable", "speed": 1.3},
    "nostalgic": {"voice": "echo", "speed": 0.85},
    "skeptical": {"voice": "sage", "speed": 0.95},
    "awkward": {"voice": "coral", "speed": 1.1},
    "mischievous": {"voice": "fable", "speed": 1.1},
    "evil": {"voice": "onyx", "speed": 0.9},
    "silly": {"voice": "shimmer", "speed": 1.3},
    "sarcastic": {"voice": "sage", "speed": 1.0},
    "bored": {"voice": "echo", "speed": 0.8},
    "cool": {"voice": "onyx", "speed": 0.95}
}


# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "Tonix AI - Cartoon Emotion Enhancer"}


@api_router.post("/enhance", response_model=EnhanceResponse)
async def enhance_dialogue(request: EnhanceRequest):
    """
    Enhance plain dialogue with cartoon-style emotional expression using Gemini AI
    and generate audio with emotion-based voice
    """
    try:
        text = request.text.strip()
        emotion = request.emotion.lower()
        
        # Validation
        if not text:
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        if emotion not in EMOTION_PROMPTS:
            raise HTTPException(status_code=400, detail=f"Unsupported emotion: {emotion}")
        
        # Get emotion-specific prompt style
        emotion_style = EMOTION_PROMPTS[emotion]
        
        # Create the AI prompt for cartoon-style enhancement
        system_prompt = f"""You are a cartoon dialogue writer who enhances plain text into emotionally expressive, exaggerated dialogue.

Your job is to transform boring, plain dialogue into vivid, cartoon-style expressions that SHOW the emotion through:
- Word choice and phrasing
- Punctuation (!!!, ..., ---)
- Sound effects when appropriate
- Exaggerated expressions
- Character voice/personality

The emotion style is: {emotion_style}

Rules:
1. Keep it SHORT and punchy (1-3 sentences max)
2. Make it sound like a cartoon character would say it
3. Exaggerate the emotion but keep the core meaning
4. Use creative punctuation and emphasis
5. NO explanations, ONLY return the enhanced dialogue
6. Make it FUN and memorable for a hackathon demo!"""

        user_prompt = f'Transform this plain dialogue into {emotion} cartoon-style: "{text}"'
        
        # Initialize Gemini chat with retry logic
        enhanced_text = await call_gemini_with_retry(system_prompt, user_prompt)
        
        # Generate audio with emotion-based voice
        audio_base64 = None
        try:
            audio_base64 = await generate_emotional_audio(enhanced_text, emotion)
        except Exception as e:
            logger.warning(f"Audio generation failed: {str(e)}")
            # Continue without audio - not critical
        
        return EnhanceResponse(
            enhanced_dialogue=enhanced_text,
            emotion=emotion,
            success=True,
            audio_base64=audio_base64
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error enhancing dialogue: {str(e)}")
        # Fallback to simple enhancement if AI fails
        fallback_text = simple_enhance(request.text, request.emotion)
        return EnhanceResponse(
            enhanced_dialogue=fallback_text,
            emotion=request.emotion,
            success=False,
            error=f"AI enhancement failed, using fallback: {str(e)}"
        )


async def call_gemini_with_retry(system_prompt: str, user_prompt: str, max_retries: int = 3) -> str:
    """
    Call Gemini API with retry logic and error handling
    """
    api_key = os.getenv("EMERGENT_LLM_KEY") or os.getenv("GEMINI_API_KEY")
    
    if not api_key:
        raise Exception("No API key found. Please set EMERGENT_LLM_KEY or GEMINI_API_KEY")
    
    for attempt in range(max_retries):
        try:
            # Initialize Gemini chat
            chat = LlmChat(
                api_key=api_key,
                session_id=f"tonix-{uuid.uuid4()}",
                system_message=system_prompt
            ).with_model("gemini", "gemini-3-flash-preview")
            
            # Send message and get response
            user_message = UserMessage(text=user_prompt)
            response = await chat.send_message(user_message)
            
            # Validate response
            if response and len(response.strip()) > 0:
                return response.strip()
            else:
                raise Exception("Empty response from Gemini")
                
        except Exception as e:
            logger.warning(f"Gemini API attempt {attempt + 1} failed: {str(e)}")
            if attempt == max_retries - 1:
                raise Exception(f"All {max_retries} attempts failed: {str(e)}")
            await asyncio.sleep(1)  # Wait 1 second before retry
    
    raise Exception("Failed to get response from Gemini")


async def generate_emotional_audio(text: str, emotion: str, max_retries: int = 2) -> str:
    """
    Generate audio from text with emotion-based voice configuration
    Returns base64 encoded MP3 audio
    """
    api_key = os.getenv("EMERGENT_LLM_KEY")
    
    if not api_key:
        raise Exception("No API key found for TTS")
    
    # Get emotion-specific voice configuration
    voice_config = EMOTION_VOICE_CONFIG.get(emotion, {"voice": "alloy", "speed": 1.0})
    
    for attempt in range(max_retries):
        try:
            # Initialize TTS
            tts = OpenAITextToSpeech(api_key=api_key)
            
            # Clean text for TTS (remove excessive punctuation that might break)
            clean_text = text.replace("*", "").replace("~", "")
            
            # Generate audio with emotion-based voice
            audio_base64 = await tts.generate_speech_base64(
                text=clean_text,
                model="tts-1",  # Standard quality for speed
                voice=voice_config["voice"],
                speed=voice_config["speed"]
            )
            
            return audio_base64
            
        except Exception as e:
            logger.warning(f"TTS attempt {attempt + 1} failed: {str(e)}")
            if attempt == max_retries - 1:
                raise Exception(f"TTS generation failed: {str(e)}")
            await asyncio.sleep(0.5)
    
    raise Exception("Failed to generate audio")


def simple_enhance(text: str, emotion: str) -> str:
    """
    Simple fallback enhancement when AI fails
    """
    emotion_lower = emotion.lower()
    
    enhancements = {
        "happy": f"{text}! This is amazing!! 😄",
        "sad": f"{text}... it's just not the same anymore... 😢",
        "angry": f"{text}! SERIOUSLY?! I'm DONE with this!! 😡",
        "fear": f"{text}... wait, something doesn't feel right... 😨",
        "excited": f"{text}!!! I CAN'T BELIEVE THIS IS HAPPENING!!! 🤩",
        "love": f"{text}... you mean everything to me ❤️",
        "surprised": f"{text}?! WHAT?! NO WAY!! 😲",
        "disgust": f"Ugh... {text}... that's just gross 🤢",
    }
    
    return enhancements.get(emotion_lower, f"{text} *{emotion}*")


@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    
    # Convert to dict and serialize datetime to ISO string for MongoDB
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    _ = await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    # Exclude MongoDB's _id field from the query results
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    
    # Convert ISO string timestamps back to datetime objects
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    
    return status_checks

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()