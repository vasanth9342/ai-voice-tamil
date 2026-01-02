import os
from elevenlabs import VoiceSettings
from elevenlabs.client import ElevenLabs
from dotenv import load_dotenv
import tempfile
import base64

load_dotenv()

class ElevenLabsVoiceService:
    """ElevenLabs Text-to-Speech service with Tamil support - FEMALE VOICE VERSION"""
    
    def __init__(self):
        api_key = os.getenv('ELEVENLABS_API_KEY')
        if api_key:
            try:
                self.client = ElevenLabs(api_key=api_key)
                print("✅ ElevenLabs initialized successfully")
            except Exception as e:
                print(f"❌ ElevenLabs initialization failed: {e}")
                self.client = None
        else:
            self.client = None
            print("⚠️ No ELEVENLABS_API_KEY found - will use browser TTS")
        
        # UPDATED: Soft, lovely female voice IDs - using Lily (warm, friendly female voice)
        self.voice_ids = {
            'ta-IN': 'pFZP5JQG7iQjIQuC4Bku',  # Lily - Multilingual v2 (Soft, Friendly Female)
            'en-IN': 'pFZP5JQG7iQjIQuC4Bku',  # Lily - Perfect for Indian English too
            'en-US': 'pFZP5JQG7iQjIQuC4Bku'   # Lily - Warm and pleasant (Female)
        }
        
        print("🎤 Voice Configuration:")
        print("   Tamil (ta-IN): Lily (Soft, Lovely Female)")
        print("   Tanglish (en-IN): Lily (Soft, Lovely Female)")
        print("   English (en-US): Lily (Soft, Lovely Female)")
    
    def generate_speech(self, text, language='en-IN', output_path=None):
        """
        Generate speech from text using ElevenLabs with error handling
        
        Args:
            text: Text to convert to speech
            language: Language code (ta-IN, en-IN, en-US)
            output_path: Optional path to save audio file
        
        Returns:
            Base64 encoded audio or None if failed
        """
        if not self.client:
            print("[ELEVENLABS] No client available")
            return None
        
        try:
            # Get appropriate voice ID
            voice_id = self.voice_ids.get(language, self.voice_ids['en-IN'])
            
            # Truncate very long text to avoid timeouts
            max_chars = 500
            if len(text) > max_chars:
                text = text[:max_chars] + "..."
            
            print(f"[ELEVENLABS] Generating speech: {text[:80]}... (lang: {language}, voice: Female)")
            
            # Use text_to_speech.convert
            audio_generator = self.client.text_to_speech.convert(
                voice_id=voice_id,
                optimize_streaming_latency="0",
                output_format="mp3_44100_128",
                text=text,
                model_id="eleven_multilingual_v2",
                voice_settings=VoiceSettings(
                    stability=0.65,           # Increased for smoother, more consistent voice
                    similarity_boost=0.85,    # Higher for more natural sound
                    style=0.35,               # Add some expressiveness
                    use_speaker_boost=True
                )
            )
            
            # Collect audio bytes from generator
            audio_bytes = b""
            for chunk in audio_generator:
                if chunk:
                    audio_bytes += chunk
            
            if not audio_bytes:
                print("[ELEVENLABS] ❌ No audio data generated")
                return None
            
            # Convert to base64
            audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
            
            print(f"[ELEVENLABS] ✅ Generated {len(audio_base64)} bytes of audio (Female voice)")
            return audio_base64
                
        except Exception as e:
            print(f"❌ ElevenLabs error: {e}")
            print(f"[ELEVENLABS] Full error details: {type(e).__name__}: {str(e)}")
            return None


# Test function
if __name__ == "__main__":
    service = ElevenLabsVoiceService()
    
    if service.client:
        print("\n🧪 Testing ElevenLabs service with FEMALE voices...")
        
        # Test 1: English
        print("\n1. Testing English (Soft Female - Lily):")
        audio = service.generate_speech("Hello, this is a test.", "en-US")
        print(f"Result: {'✅ Success' if audio else '❌ Failed'}")
        
        # Test 2: Tanglish
        print("\n2. Testing Tanglish (Soft Female - Lily):")
        audio = service.generate_speech("Vanakkam! Ungalukku loan venum-a?", "en-IN")
        print(f"Result: {'✅ Success' if audio else '❌ Failed'}")
        
        # Test 3: Tamil
        print("\n3. Testing Tamil (Soft Female - Lily):")
        audio = service.generate_speech("வணக்கம்! உங்களுக்கு கடன் வேண்டுமா?", "ta-IN")
        print(f"Result: {'✅ Success' if audio else '❌ Failed'}")
    else:
        print("❌ Cannot test - ElevenLabs not initialized")