# 🎤 AI Voice Conversation Simulator

An advanced AI-powered voice conversation simulator with **Tamil, Tanglish, and English** support. Features real-time speech recognition, natural language processing, and intelligent conversation flow management.

## ✨ Features

### 🌍 Multi-Language Support
- **Tamil (தமிழ்)** - Pure Tamil conversations
- **Tanglish** - Natural Tamil-English mix (Recommended)
- **English** - Full English support

### 🎯 Core Features
- **Real-time Voice Recognition** - Browser-based speech-to-text
- **AI-Powered Responses** - GPT-4 powered conversation intelligence
- **Natural Voice Output** - ElevenLabs TTS with soft female voice (Lily)
- **Interruption Detection** - 12-level echo protection system
- **Smart Meeting Scheduling** - Automatic end on confirmed bookings
- **Excel Logging** - Comprehensive conversation analytics

### 🏢 Industry Support
- **Banking** - Personal loans, credit cards
- **Real Estate** - Property inquiries, site visits
- **Medical** - Health checkups, consultations

## 📋 Prerequisites

- Python 3.8+
- Modern web browser (Chrome, Edge, Safari)
- Microphone access
- API Keys:
  - OpenAI API key
  - ElevenLabs API key

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd ai-voice-conversation-simulator
```

### 2. Create Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_openai_api_key_here
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
FLASK_ENV=development
FLASK_DEBUG=True
```

### 5. Run the Application
```bash
python app.py
```

The application will be available at: `http://localhost:5000`

## 📦 Dependencies

```txt
flask==3.0.0
flask-cors==4.0.0
openai==1.3.0
python-dotenv==1.0.0
pandas==2.1.3
openpyxl==3.1.2
elevenlabs==0.2.27
```

## 🎯 Usage

### Starting a Conversation

1. **Select Language**
   - Choose Tamil (தமிழ்), Tanglish, or English from the dropdown

2. **Enter Customer Details**
   - Customer name
   - Phone number
   - Sector (Banking, Real Estate, Medical)

3. **Start Voice Conversation**
   - Click "Start Voice Conversation"
   - Allow microphone access when prompted
   - AI will greet the customer and begin conversation

### During Conversation

- **Speaking**: The AI speaks naturally in your selected language
- **Listening**: Speak clearly when the "Listening" indicator appears
- **Interrupting**: You can interrupt the AI naturally - the system will detect valid interruptions
- **Ending**: Conversation ends automatically when:
  - Meeting/appointment is confirmed with specific time
  - Customer explicitly says they're not interested
  - Customer says goodbye
  - Natural conclusion is reached

### After Conversation

- View conversation summary with:
  - Duration
  - Interest level
  - Lead score (1-10)
  - Recommended next action
- All data automatically saved to Excel file

## 📊 Excel Logging

Conversations are automatically logged to `voicetamil2_conversations_log.xlsx` with:

- Conversation metadata (date, time, duration)
- Customer information
- AI agent details
- Language used
- Interest level and lead score
- Recommended actions
- Full conversation transcript

## 🔧 Configuration

### Language-Specific Behavior

**Tamil (ta-IN)**
- Pure Tamil responses only
- Tamil script (தமிழ் எழுத்துக்கள்)
- Short, conversational sentences

**Tanglish (en-IN)** - Recommended
- Natural mix of Tamil and English
- Latin script (English letters)
- Follows natural Tamil Nadu speech patterns
- Example: "Ungalukku loan venum-a illa credit card-a?"

**English (en-US)**
- Standard English
- Professional tone
- Clear and concise

### Voice Settings

The system uses ElevenLabs' **Lily** voice (soft, lovely female voice):
- Stability: 0.65 (smooth, consistent)
- Similarity: 0.85 (natural sound)
- Style: 0.35 (expressive)
- Model: Multilingual v2

## 🛡️ Interruption Detection

12-level protection system prevents false interruptions:
1. Exact match blocking
2. Reverse match detection
3. Sentence fragment filtering
4. Unlimited phrase matching
5. Word overlap analysis (50% threshold)
6. Keyword combination checking
7. Interim stability waiting
8. Confidence filtering (75% minimum)
9. Length validation
10. Filler word blocking
11. Partial match detection
12. Timing-based filtering

## 📱 Browser Compatibility

- ✅ Chrome/Edge (Recommended)
- ✅ Safari (macOS/iOS)
- ⚠️ Firefox (Limited speech recognition support)
- ❌ Internet Explorer (Not supported)

## 🐛 Troubleshooting

### Microphone Not Working
- Check browser permissions
- Ensure microphone is not used by another application
- Try refreshing the page

### Speech Recognition Errors
- Speak clearly and at moderate pace
- Reduce background noise
- Check internet connection

### AI Not Responding
- Verify OpenAI API key is valid
- Check API quota/billing
- Review console logs for errors

### Voice Output Issues
- Verify ElevenLabs API key
- Check browser audio settings
- Ensure speakers/headphones are connected

## 📝 API Keys Setup

### OpenAI API Key
1. Visit https://platform.openai.com/api-keys
2. Create new secret key
3. Add to `.env` file

### ElevenLabs API Key
1. Visit https://elevenlabs.io/
2. Go to Profile → API Keys
3. Generate new key
4. Add to `.env` file

## 🔒 Security Notes

- Never commit `.env` file to version control
- Keep API keys secure
- Rotate keys regularly
- Monitor API usage for unusual activity

## 📊 Performance Tips

- Use Tanglish mode for best Tamil support
- Ensure stable internet connection
- Close unnecessary browser tabs
- Use headphones to prevent echo

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

[Your License Here]

## 👥 Support

For issues or questions:
- Open an issue on GitHub
- Contact: [Your Contact Info]

## 🎉 Acknowledgments

- OpenAI for GPT-4 API
- ElevenLabs for voice synthesis
- Flask framework
- Web Speech API

---

**Version**: 2.0  
**Last Updated**: January 2026  
**Status**: Production Ready ✅