import os
from openai import OpenAI
from dotenv import load_dotenv
import json
from datetime import datetime

load_dotenv()

class TamilAIConversationService:
    """AI service with Tamil/Tanglish support - FIXED VERSION"""

    def __init__(self):
        api_key = os.getenv('OPENAI_API_KEY')
        if api_key:
            self.client = OpenAI(api_key=api_key)
            self.model = "gpt-4o-mini"
            print(f"✅ Using OpenAI API with Tamil support (model: {self.model})")
        else:
            self.client = None
            print("⚠️ No OPENAI_API_KEY found")

        # Agent personas in Tamil/Tanglish
        self.agent_personas = {
            'banking': {
                'name': 'Sarah',
                'name_tamil': 'சாரா',
                'company': 'SDFC Bank',
                'personality': 'professional, trustworthy, financially knowledgeable',
                'expertise': 'personal loans, credit cards, banking services',
                'expertise_tamil': 'தனிநபர் கடன்கள், கிரெடிட் கார்டுகள், வங்கி சேவைகள்'
            },
            'real_estate': {
                'name': 'Ankita',
                'name_tamil': 'அன்கிதா',
                'company': 'City Developers',
                'personality': 'enthusiastic, helpful, property expert',
                'expertise': 'residential properties, real estate investment',
                'expertise_tamil': 'குடியிருப்பு சொத்துக்கள், ரியல் எஸ்டேட் முதலீடு'
            },
            'medical': {
                'name': 'Lisa',
                'name_tamil': 'லிசா',
                'company': 'City Medical Center',
                'personality': 'caring, empathetic, health-focused',
                'expertise': 'health checkups, medical consultations, preventive care',
                'expertise_tamil': 'உடல்நலப் பரிசோதனைகள், மருத்துவ ஆலோசனைகள், தடுப்பு பராமரிப்பு'
            }
        }

        # Language-specific instructions
        self.language_styles = {
            'ta-IN': {
                'name': 'Pure Tamil',
                'instruction': '''Respond in PURE TAMIL (தமிழ்) only. 

CRITICAL RULES:
1. Use ONLY Tamil words - NO English except brand names (SDFC Bank, City Developers)
2. Use Tamil grammar and sentence structure
3. Write in Tamil script (தமிழ் எழுத்துக்கள்)
4. Keep responses SHORT (2-3 sentences)
5. Use simple, conversational Tamil

GOOD EXAMPLES:
✅ "உங்களுக்கு என்ன வேண்டும்?"
✅ "உங்கள் மாத சம்பளம் எவ்வளவு?"
✅ "நாளை காலை பத்து மணிக்கு அழைக்கலாமா?"

BAD EXAMPLES:
❌ "What do you want?" (English)
❌ "Loan venum-a?" (Mixed)
❌ Long paragraphs

Speak naturally like a Tamil-speaking professional.'''
            },
            'en-IN': {
                'name': 'Tanglish',
                'instruction': '''Respond in TANGLISH (Tamil-English mix) - natural mixing like Tamil Nadu people speak.

CRITICAL RULES:
1. Mix Tamil and English NATURALLY
2. Use Tamil grammar with English words
3. Write in LATIN SCRIPT (English letters)
4. Keep it SHORT (2-3 sentences MAX)
5. Sound conversational and friendly

PRONUNCIATION GUIDE - Write these words EXACTLY:
- Vanakkam (வணக்கம்) - NOT "Hello"
- venum (வேணும்) - means "want"
- irukku (இருக்கு) - means "is/have"
- sollunga (சொல்லுங்க) - means "tell me"
- pannunga (பண்ணுங்க) - means "do"
- naan (நான்) - means "I"
- ungalukku (உங்களுக்கு) - means "for you"
- eppo (எப்போ) - means "when"
- evlo (எவ்ளோ) - means "how much"

GOOD EXAMPLES:
✅ "Ungalukku loan venum-a illa credit card-a?"
✅ "Monthly salary evlo irukku?"
✅ "Naalaikku morning 10 AM-ku call pannalam?"
✅ "Interest rate romba nalladu, apply pannunga"

BAD EXAMPLES:
❌ "Do you want loan or credit card?" (Pure English)
❌ "உங்களுக்கு கடன் வேண்டுமா?" (Pure Tamil)
❌ Long sentences

Mix naturally like: "Ungalukku enna type property venum - 1BHK, 2BHK illa 3BHK?"'''
            },
            'en-US': {
                'name': 'English',
                'instruction': 'Respond in clear English only. Keep responses SHORT (2-3 sentences). Be professional and friendly.'
            }
        }

    def generate_response(self, customer_response, conversation_history, customer_info, 
                         conversation_state, customer_preference=None, current_stage=None, 
                         language='en-IN', collected_info=None):
        """Generate AI responses in specified language with better context tracking"""
        if not self.client:
            return self._get_fallback_response(customer_response, customer_info['sector'], language)

        sector = customer_info['sector']
        agent = self.agent_personas[sector]

        # Initialize collected info tracking
        if collected_info is None:
            collected_info = {}

        # Determine stage with better logic
        if current_stage is None:
            current_stage = self._determine_stage(conversation_history, sector, customer_preference, collected_info)

        trimmed_history = conversation_history[-6:] if len(conversation_history) > 6 else conversation_history

        messages = self._build_context(
            customer_response, trimmed_history, customer_info, conversation_state, 
            agent, customer_preference, current_stage, language, collected_info
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=150,
                temperature=0.7,
                presence_penalty=0.3,
                frequency_penalty=0.2,
                timeout=8
            )

            ai_response = response.choices[0].message.content.strip()
            
            # Validate language compliance
            ai_response = self._validate_language_compliance(ai_response, language)
            
            # Update collected info
            self._extract_information(customer_response, collected_info, sector)
            
            # Analyze response
            analysis = self._analyze_response(ai_response, customer_response, trimmed_history, sector, current_stage, collected_info)
            
            return {
                'ai_response': ai_response,
                'analysis': analysis,
                'current_stage': current_stage,
                'collected_info': collected_info
            }

        except Exception as e:
            print(f"Error calling OpenAI API: {e}")
            return self._get_fallback_response(customer_response, sector, language)

    def _extract_information(self, response, collected_info, sector):
        """Extract and store information from customer response"""
        response_lower = response.lower()
        original_response = response
        
        # Extract salary information
        if sector == 'banking':
            # IMPROVED: Extract numbers from Tamil/Tanglish responses
            import re
            
            # Look for patterns like "20 thousand", "25000", "20k", "20 லைவ்"
            number_patterns = [
                (r'(\d+)\s*(?:thousand|k|லைவ்|லட்சம்|ஆயிரம்)', lambda m: int(m.group(1)) * 1000),
                (r'(\d+)\s*(?:lakh|lakhs)', lambda m: int(m.group(1)) * 100000),
                (r'(\d{5,})', lambda m: int(m.group(1))),  # Direct 5+ digit numbers
                (r'(\d{2})\s*(?:thousand|k|லைவ்|ஆயிரம்)', lambda m: int(m.group(1)) * 1000),
            ]
            
            for pattern, converter in number_patterns:
                match = re.search(pattern, response_lower)
                if match:
                    try:
                        salary_value = converter(match)
                        if 10000 <= salary_value <= 500000:  # Reasonable salary range
                            collected_info['salary'] = salary_value
                            print(f"[INFO] ✅ Extracted salary: {salary_value} from '{response}'")
                            break
                    except:
                        continue
            
            # Fallback: Look for standalone numbers that might be salary
            if 'salary' not in collected_info:
                numbers = re.findall(r'\d+', response)
                for num_str in numbers:
                    num = int(num_str)
                    if 15 <= num <= 200:  # Likely thousands (15k-200k)
                        collected_info['salary'] = num * 1000
                        print(f"[INFO] ✅ Extracted salary (assumed thousands): {num * 1000}")
                        break
                    elif 15000 <= num <= 500000:  # Direct salary
                        collected_info['salary'] = num
                        print(f"[INFO] ✅ Extracted salary: {num}")
                        break
            
            # Check for "no EMI" responses
            no_emi_phrases = ['illa', 'இல்ல', 'இல்லை', 'no', 'illai', 'இல்ல.', 'no emi', 'emi illa']
            if any(phrase in response_lower for phrase in no_emi_phrases):
                if 'salary' in collected_info and 'existing_emi' not in collected_info:
                    collected_info['existing_emi'] = 'no'
                    print(f"[INFO] ✅ Extracted: No existing EMI")

    def _validate_language_compliance(self, response, language):
        """Ensure response follows language rules"""
        if language == 'en-IN':
            # Tanglish should be in Latin script
            if any('\u0B80' <= char <= '\u0BFF' for char in response):
                print(f"⚠️ WARNING: Tanglish response has Tamil script: {response}")
        
        # Remove excessive spaces
        response = ' '.join(response.split())
        
        return response.strip()

    def _build_context(self, customer_response, conversation_history, customer_info, 
                      conversation_state, agent, customer_preference, current_stage, language, collected_info):
        """Build context with language-specific instructions and better tracking"""
        sector = customer_info['sector']
        customer_name = customer_info['name']
        current_date = datetime.now().strftime('%Y-%m-%d')
        
        lang_style = self.language_styles.get(language, self.language_styles['en-IN'])
        stage_instructions = self._get_stage_instructions(sector, current_stage, customer_preference, language, collected_info)

        # Build information gathered summary
        info_summary = self._build_info_summary(collected_info, sector, language)

        system_prompt = f"""You are {agent['name']}, a {agent['personality']} representative from {agent['company']}.

🎯 LANGUAGE REQUIREMENT (MOST IMPORTANT):
{lang_style['instruction']}

Date: {current_date}
Customer: {customer_name}
Sector: {sector}

YOUR IDENTITY:
- You are {agent['name']} from {agent['company']}
- When asked "who are you" or "உன் பேர் என்ன", respond with your name and company in the conversation language

CONVERSATION STAGE: {current_stage}
{stage_instructions}

INFORMATION ALREADY COLLECTED:
{info_summary}

CRITICAL BANKING RULES (VERY IMPORTANT):
1. YOU provide interest rates - NEVER ask customer what rate they want
2. YOU explain loan terms - customer doesn't tell YOU
3. Only ask for: salary, existing EMI/loans, when to call
4. NEVER say "meeting confirmed" until you have SPECIFIC time from customer
5. NEVER say goodbye ("take care", "have a great day") UNLESS meeting time is confirmed

MEETING CONFIRMATION PROTOCOL:
- If customer says general acknowledgment ("okay", "சரி") without specific time → ASK for specific time
- If customer says specific time ("8 AM", "நாளை காலை") → Confirm with "Perfect! Naalaikku [TIME]-ku callback schedule pannitten. Executive call pannuvanga. Have a great day!"
- NEVER combine "meeting confirmed" + asking another question

CRITICAL CONTEXT AWARENESS RULES:
1. NEVER ask for information you already have
2. If customer says "இல்ல" (no) or "illa" after you asked about EMI/loans, it means "no existing loans"
3. If customer gets frustrated ("I already told you"), apologize briefly and move forward
4. If you have salary info, DON'T ask for it again
5. ALWAYS respond in the specified language style - THIS IS MANDATORY
6. Keep responses SHORT (2-3 sentences MAX) - NO LONG PARAGRAPHS
7. Once meeting confirmed with time, say goodbye warmly and STOP

Recent conversation:
{json.dumps(conversation_history[-4:], indent=2)}

Customer just said: "{customer_response}"

⚠️ CRITICAL: 
- Respond ONLY in {lang_style['name']}
- If you already have info, DON'T ask again
- If meeting scheduled, thank and end
- If customer frustrated, apologize and progress
- NEVER ask customer to tell YOU what interest rate/terms they want"""

        messages = [{"role": "system", "content": system_prompt}]
        
        for entry in conversation_history[-4:]:
            if entry.startswith("AI Agent:"):
                messages.append({"role": "assistant", "content": entry.replace("AI Agent: ", "")})
            elif entry.startswith("Customer:"):
                messages.append({"role": "user", "content": entry.replace("Customer: ", "")})
        
        messages.append({"role": "user", "content": customer_response})
        return messages

    def _build_info_summary(self, collected_info, sector, language):
        """Build a summary of collected information"""
        if not collected_info:
            return "None yet - start collecting information"
        
        summary_parts = []
        
        if sector == 'banking':
            if 'salary' in collected_info:
                summary_parts.append(f"✓ Salary: {collected_info['salary']}")
            if 'existing_emi' in collected_info:
                summary_parts.append(f"✓ Existing EMI: {collected_info['existing_emi']}")
        
        if summary_parts:
            return "\n".join(summary_parts)
        else:
            return "None yet - start collecting information"

    def _get_stage_instructions(self, sector, stage, customer_preference, language, collected_info):
        """Get stage instructions with collected info awareness"""
        
        # Check what info we already have
        has_salary = 'salary' in collected_info
        has_emi_info = 'existing_emi' in collected_info
        
        if language == 'en-IN':
            if sector == 'banking':
                instructions = {
                    'identify_need': """
GOAL: Find out what product they want (personal loan or credit card).
NEXT: Move to eligibility check.
ASK: "Ungalukku loan venum-a illa credit card-a?"
EXAMPLE: "Ungalukku enna interest irukku - personal loan-a illa credit card-a?"
                    """,
                    'check_eligibility': f"""
GOAL: Collect eligibility information (salary, existing loans).
PRODUCT: {customer_preference or 'banking product'}

ALREADY COLLECTED: {self._build_info_summary(collected_info, sector, language)}

WHAT TO ASK NEXT:
{"- ✓ Salary already collected - DON'T ask again!" if has_salary else "- ASK: Monthly salary evlo?"}
{"- ✓ EMI info already collected - DON'T ask again!" if has_emi_info else "- ASK: Existing loan EMI irukka?"}
{"- MOVE TO: Schedule meeting" if (has_salary and has_emi_info) else ""}

EXAMPLES:
- "Ungaloda monthly salary evlo?"
- "Ippo existing loan EMI irukka?"

BANKING PROTOCOL:
- Tell them: "Personal loan-ku interest rate 10%-12% start aagum"
- Explain: "3-5 years-ku loan kudukka mudiyum"
- DON'T ask them what rate they want!

CRITICAL: If you already have this info, DON'T ask again! Move to scheduling.
                    """,
                    'schedule_meeting': f"""
GOAL: Schedule meeting or callback with SPECIFIC TIME.

CURRENT SITUATION:
- Customer might have just provided a time or general acknowledgment
- You MUST get SPECIFIC time before confirming

PROTOCOL:
1. If customer said specific time ("10 AM", "நாளைக்கு காலை") → CONFIRM and END
   - Response: "Perfect! Naalaikku [TIME]-ku callback schedule pannitten. Executive call pannuvanga. Have a great day!"
   
2. If customer said vague ("okay", "சரி", "yes") → ASK for specific time
   - Response: "Eppo convenient-a irukkum? Naalaikku morning 10 AM illa afternoon 2 PM?"

EXAMPLES:
- "Eppo convenient-a irukkum call panna?"
- "Naalaikku morning 10 AM-ku call pannalam-a?"

❌ NEVER DO THIS:
- "Meeting confirm pannirukken! Eppo call pannalam?" (contradictory!)
- "Thank you! When should I call?" (goodbye + question!)

CONFIRMATION FORMAT (when you have specific time):
"Perfect! [TIME]-ku callback schedule pannitten. Executive call pannuvanga. Have a great day!"

NEVER just end without confirming the time back to the customer!
                    """
                }
            elif sector == 'real_estate':
                instructions = {
                    'identify_need': """
GOAL: Find out property type (1/2/3 BHK).
ASK: "Enna type property venum - 1BHK, 2BHK, illa 3BHK?"
EXAMPLE: "Ungalukku epdi property venum?"
                    """,
                    'schedule_site_visit': """
GOAL: Schedule site visit with SPECIFIC time.
ASK: "Eppo property paakka varalam? Weekend-a illa next week-a?"
EXAMPLE: "Saturday illa Sunday-ku site visit arrange pannalam-a?"

CONFIRMATION: Only say confirmed when you have specific day/time!
                    """
                }
            else:  # medical
                instructions = {
                    'identify_need': """
GOAL: Find out service needed (checkup, consultation).
ASK: "Ungalukku enna service venum - routine checkup-a illa consultation-a?"
EXAMPLE: "Health checkup-a venum illa doctor consultation-a?"
                    """,
                    'schedule_appointment': """
GOAL: Schedule appointment with SPECIFIC time.
ASK: "Eppo convenient? Naalaikku 10 AM, 2 PM, illa 5 PM slots irukku."
EXAMPLE: "Which day best ungalukku - Monday illa Tuesday?"

CONFIRMATION: Only say confirmed when you have specific day/time!
                    """
                }
        
        elif language == 'ta-IN':
            if sector == 'banking':
                instructions = {
                    'identify_need': """
இலக்கு: வாடிக்கையாளருக்கு என்ன தேவை என்பதைக் கண்டறியவும் (தனிநபர் கடன் அல்லது கிரெடிட் கார்டு).
கேள்வி: "உங்களுக்கு கடன் வேண்டுமா அல்லது கிரெடிட் கார்டு வேண்டுமா?"
                    """,
                    'check_eligibility': f"""
இலக்கு: தகுதி சரிபார்க்கவும் (சம்பளம், தற்போதுள்ள கடன்கள்).

ஏற்கனவே சேகரிக்கப்பட்டது: {self._build_info_summary(collected_info, sector, language)}

{"✓ சம்பளம் சேகரிக்கப்பட்டது - மீண்டும் கேட்காதீர்கள்!" if has_salary else "கேள்வி: மாத சம்பளம் என்ன?"}
{"✓ EMI தகவல் சேகரிக்கப்பட்டது - மீண்டும் கேட்காதீர்கள்!" if has_emi_info else "கேள்வி: தற்போதைய கடன் EMI உள்ளதா?"}
                    """,
                    'schedule_meeting': """
இலக்கு: சந்திப்பு அல்லது திரும்ப அழைப்பு ஏற்படுத்தவும்.
கேள்வி: "எப்போது வசதியாக இருக்கும் அழைக்க?"
உதாரணம்: "நாளை காலை பத்து மணிக்கு அழைக்கலாமா?"
                    """
                }
        
        else:  # English
            if sector == 'banking':
                instructions = {
                    'identify_need': """
GOAL: Find out what they need (personal loan or credit card).
ASK: "What interests you - personal loan or credit card?"
                    """,
                    'check_eligibility': f"""
GOAL: Check eligibility (salary, existing loans).

ALREADY COLLECTED: {self._build_info_summary(collected_info, sector, language)}

{"✓ Salary collected - DON'T ask again!" if has_salary else "ASK: Monthly salary"}
{"✓ EMI info collected - DON'T ask again!" if has_emi_info else "ASK: Existing EMI"}

TELL THEM: "Our personal loan interest rates start at 10-12%"
DON'T ask them what rate they want!
                    """,
                    'schedule_meeting': """
GOAL: Schedule meeting or callback with SPECIFIC TIME.
ASK: "When would be convenient for our executive to call you?"
EXAMPLE: "Would tomorrow at 10 AM work for you?"

NEVER say "meeting confirmed" without specific time!
                    """
                }
        
        return instructions.get(stage, '')

    def _determine_stage(self, conversation_history, sector, customer_preference, collected_info):
        """Determine conversation stage with better logic"""
        history_text = ' '.join(conversation_history).lower()
        
        if sector == 'banking':
            # Check if ready to schedule
            has_salary = 'salary' in collected_info
            has_emi = 'existing_emi' in collected_info
            
            if any(word in history_text for word in ['meeting', 'appointment', 'callback', 'schedule', 'சந்திப்பு', 'அழைப்பு']):
                return 'schedule_meeting'
            elif has_salary and has_emi:
                # All info collected, move to scheduling
                return 'schedule_meeting'
            elif any(word in history_text for word in ['salary', 'income', 'eligible', 'சம்பளம்', 'வருமானம்']) or customer_preference:
                return 'check_eligibility'
            else:
                return 'identify_need'
        
        elif sector == 'real_estate':
            if any(word in history_text for word in ['visit', 'site', 'பார்வை', 'இடம்']):
                return 'schedule_site_visit'
            else:
                return 'identify_need'
        
        else:  # medical
            if any(word in history_text for word in ['appointment', 'schedule', 'நேரம்', 'சந்திப்பு']):
                return 'schedule_appointment'
            else:
                return 'identify_need'
        
        return 'identify_need'

    def _analyze_response(self, ai_response, customer_response, conversation_history, sector, current_stage, collected_info):
        """Analyze conversation with collected info awareness"""
        response_lower = customer_response.lower()
        ai_lower = ai_response.lower()
        
        # Check for explicit disinterest
        if any(phrase in response_lower for phrase in ['not interested', 'வேண்டாம்', 'தேவை இல்லை', 'no thanks', 'vendam', 'thevai illai']):
            return {
                'interest_level': 'Not Interested',
                'continue_conversation': False,
                'end_reason': 'explicit_disinterest',
                'lead_score': 2,
                'meeting_scheduled': False
            }
        
        # Check for meeting confirmation - ONLY if we have specific time
        if current_stage in ['schedule_meeting', 'schedule_site_visit', 'schedule_appointment']:
            time_words = ['10', '11', '2', '3', '4', '5', 'am', 'pm', 
                         'morning', 'afternoon', 'evening', 'காலை', 'மதியம்', 'மாலை',
                         'tomorrow', 'நாளை', 'naalaikku', 'nallaiku',
                         'monday', 'tuesday', 'wednesday', 'thursday', 'friday',
                         'திங்கள்', 'செவ்வாய்', 'புதன்', 'வியாழன்', 'வெள்ளி']
            
            has_time = any(word in response_lower for word in time_words)
            
            # CRITICAL: Check if AI ACTUALLY confirmed with specific time
            ai_confirmed = any(phrase in ai_lower for phrase in [
                'schedule pannitten', 'callback schedule', 'set pannitten',
                'fix pannitten', 'confirm pannitten', 'appointment scheduled'
            ])
            
            # Check if AI said goodbye
            ai_said_goodbye = any(phrase in ai_lower for phrase in [
                'have a great day', 'take care', 'have a wonderful day'
            ])
            
            # Only mark as scheduled if: customer gave time AND AI confirmed it AND AI said goodbye
            if has_time and ai_confirmed and ai_said_goodbye:
                return {
                    'interest_level': 'High',
                    'continue_conversation': False,
                    'end_reason': 'meeting_scheduled',
                    'lead_score': 9,
                    'meeting_scheduled': True
                }
            
            # If customer gave time but AI hasn't confirmed yet, continue
            if has_time and not ai_confirmed:
                return {
                    'interest_level': 'High',
                    'continue_conversation': True,
                    'end_reason': None,
                    'lead_score': 8,
                    'meeting_scheduled': False
                }
        
        # Check if we have enough info to proceed
        if sector == 'banking' and current_stage == 'check_eligibility':
            if 'salary' in collected_info and 'existing_emi' in collected_info:
                # All info collected
                return {
                    'interest_level': 'High',
                    'continue_conversation': True,
                    'end_reason': None,
                    'lead_score': 7,
                    'meeting_scheduled': False,
                    'ready_to_schedule': True
                }
        
        # Default: continue
        return {
            'interest_level': 'Medium',
            'continue_conversation': True,
            'end_reason': None,
            'lead_score': 6,
            'meeting_scheduled': False
        }

    def generate_opening_message(self, customer_info, language='en-IN'):
        """Generate opening message in specified language"""
        agent = self.agent_personas[customer_info['sector']]
        customer_name = customer_info['name']
        
        if not self.client:
            return self._fallback_opening(customer_info, language)

        lang_style = self.language_styles.get(language, self.language_styles['en-IN'])

        system_prompt = f"""You are {agent['name']} from {agent['company']}.

🎯 LANGUAGE REQUIREMENT (CRITICAL):
{lang_style['instruction']}

Write ONE warm opening line to {customer_name} about {agent['expertise']}.

REQUIREMENTS:
- Keep it under 25 words
- Be natural and friendly
- Start with greeting: "Vanakkam" for Tamil/Tanglish, "Hello" for English
- Mention your name and company
- Briefly mention what you offer (but don't ask questions yet)

GOOD EXAMPLES (Tanglish):
"Vanakkam {customer_name}, naan {agent['name']}, {agent['company']}-la irundhu. Ungalukku romba nalla loan offers irukku!"

BAD EXAMPLES:
❌ Long paragraphs
❌ Too much detail
❌ Wrong language
❌ Asking questions in opening

Generate opening now:"""

        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Greet {customer_name}"}
                ],
                max_tokens=80,
                temperature=0.8,
                timeout=5
            )
            opening = completion.choices[0].message.content.strip()
            
            opening = self._validate_language_compliance(opening, language)
            
            return opening
        except Exception as e:
            print(f"Error generating opening: {e}")
            return self._fallback_opening(customer_info, language)

    def _fallback_opening(self, customer_info, language):
        """Fallback opening messages"""
        sector = customer_info['sector']
        agent = self.agent_personas[sector]
        name = customer_info.get('name', 'there')
        
        if language == 'ta-IN':
            fallbacks = {
                'banking': f"வணக்கம் {name}, நான் {agent['name']}, {agent['company']}-இல் இருந்து. எங்களிடம் சிறந்த கடன் மற்றும் கிரெடிட் கார்டு வாய்ப்புகள் உள்ளன. ஆர்வம் உள்ளதா?",
                'real_estate': f"வணக்கம் {name}, நான் {agent['name']}, {agent['company']}-இல் இருந்து. புதிய குடியிருப்பு திட்டங்கள் உள்ளன. விவரங்கள் தேவையா?",
                'medical': f"வணக்கம் {name}, நான் {agent['name']}, {agent['company']}-இல் இருந்து. உடல்நலப் பரிசோதனைகள் வழங்குகிறோம். மேலும் அறிய விரும்புகிறீர்களா?"
            }
        elif language == 'en-IN':
            fallbacks = {
                'banking': f"Vanakkam {name}, naan {agent['name']}, {agent['company']}-la irundhu. Engalukku romba nalla loan mattum credit card offers irukku. Interest irukka?",
                'real_estate': f"Vanakkam {name}, naan {agent['name']}, {agent['company']}-la irundhu. Pudhusa apartments irukku ECR Road-la. Details venum-a?",
                'medical': f"Vanakkam {name}, naan {agent['name']}, {agent['company']}-la irundhu. Health checkups offer panrom. Therinjukka interest irukka?"
            }
        else:
            fallbacks = {
                'banking': f"Hello {name}, this is {agent['name']} from {agent['company']}. We have great loan and credit card offers. Interested?",
                'real_estate': f"Hello {name}, this is {agent['name']} from {agent['company']}. We have new residential projects. Want details?",
                'medical': f"Hello {name}, this is {agent['name']} from {agent['company']}. We're offering health checkups. Would you like to know more?"
            }
        
        return fallbacks.get(sector, f"Hello {name}, this is {agent['name']} from {agent['company']}.")

    def _get_fallback_response(self, customer_response, sector, language):
        """Fallback response"""
        if language == 'ta-IN':
            response = f"நன்றி. {sector} சேவைகளில் உங்களுக்கு என்ன தேவை என்று கூற முடியுமா?"
        elif language == 'en-IN':
            response = f"Thank you. {sector} services-la ungalukku enna venum-nu sollunga?"
        else:
            response = f"Thank you. Could you tell me what you're looking for in {sector} services?"
        
        return {
            'ai_response': response,
            'analysis': {
                'interest_level': 'Medium',
                'lead_score': 5,
                'continue_conversation': True,
                'end_reason': None,
                'meeting_scheduled': False
            },
            'current_stage': 'identify_need',
            'collected_info': {}
        }

    def _calculate_lead_score(self, interest_level):
        """Calculate lead score"""
        scores = {
            'High': 8,
            'Medium': 6,
            'Low': 4,
            'Not Interested': 2,
            'Unknown': 5
        }
        return scores.get(interest_level, 5)