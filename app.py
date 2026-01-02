from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import json
import os
from datetime import datetime, timedelta
import pandas as pd
import uuid
from dotenv import load_dotenv
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from pathlib import Path
import re
from elevenlabs_service import ElevenLabsVoiceService
# Import Tamil AI service instead of regular one
from ai_service_tamil import TamilAIConversationService
from conversation_flows_tamil import get_conversation_flows_tamil

load_dotenv()

app = Flask(__name__)
CORS(app)

active_conversations = {}
EXCEL_FILE_PATH = "voicetamil2_conversations_log.xlsx"

elevenlabs_service = ElevenLabsVoiceService()
def initialize_excel_file():
    """Initialize the Excel file with proper headers if it doesn't exist"""
    if not os.path.exists(EXCEL_FILE_PATH):
        df = pd.DataFrame(columns=[
            'Conversation ID', 'Date', 'Time Start', 'Time End', 'Duration (MM:SS)', 
            'Duration (Minutes)', 'Customer Name', 'Phone Number', 'Sector', 
            'Agent Name', 'Language', 'Call Status', 'Total Interactions', 'Interest Level', 
            'Lead Score (1-10)', 'Action Required', 'Next Action', 'Action Assignee',
            'Conversation Summary', 'Customer Responses Count', 'AI Responses Count',
            'Conversation Stage Reached', 'Information Gathered', 'Full Conversation Log'
        ])
        
        with pd.ExcelWriter(EXCEL_FILE_PATH, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Conversations', index=False)
            
            workbook = writer.book
            worksheet = writer.sheets['Conversations']
            
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF", size=11)
            
            for cell in worksheet[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            
            column_widths = {
                'A': 38, 'B': 12, 'C': 12, 'D': 12, 'E': 15, 'F': 15,
                'G': 20, 'H': 15, 'I': 15, 'J': 15, 'K': 15, 'L': 12, 
                'M': 15, 'N': 15, 'O': 15, 'P': 15, 'Q': 30, 'R': 20, 
                'S': 40, 'T': 20, 'U': 20, 'V': 30, 'W': 100
            }
            
            for col, width in column_widths.items():
                worksheet.column_dimensions[col].width = width
        
        print(f"✅ Created new Excel log file: {EXCEL_FILE_PATH}")
    else:
        print(f"✅ Using existing Excel log file: {EXCEL_FILE_PATH}")


def append_conversation_to_excel(conversation_data):
    """Append a conversation record to the Excel file"""
    try:
        if os.path.exists(EXCEL_FILE_PATH):
            df_existing = pd.read_excel(EXCEL_FILE_PATH, sheet_name='Conversations')
        else:
            df_existing = pd.DataFrame()
        
        new_record = pd.DataFrame([conversation_data])
        df_updated = pd.concat([df_existing, new_record], ignore_index=True)
        
        with pd.ExcelWriter(EXCEL_FILE_PATH, engine='openpyxl', mode='w') as writer:
            df_updated.to_excel(writer, sheet_name='Conversations', index=False)
            
            workbook = writer.book
            worksheet = writer.sheets['Conversations']
            
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF", size=11)
            
            for cell in worksheet[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            
            column_widths = {
                'A': 38, 'B': 12, 'C': 12, 'D': 12, 'E': 15, 'F': 15,
                'G': 20, 'H': 15, 'I': 15, 'J': 15, 'K': 15, 'L': 12, 
                'M': 15, 'N': 15, 'O': 15, 'P': 15, 'Q': 30, 'R': 20, 
                'S': 40, 'T': 20, 'U': 20, 'V': 30, 'W': 100
            }
            
            for col, width in column_widths.items():
                worksheet.column_dimensions[col].width = width
            
            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            
            for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row):
                for cell in row:
                    cell.border = thin_border
                    cell.alignment = Alignment(vertical='top', wrap_text=True)
        
        print(f"✅ Conversation saved to Excel: {conversation_data['Customer Name']} - {conversation_data['Sector']} - {conversation_data.get('Language', 'N/A')}")
        return True
        
    except Exception as e:
        print(f"❌ Error saving to Excel: {e}")
        return False


def is_off_topic_question(response):
    """Check if the response is off-topic"""
    response_lower = response.lower().strip()
    
    # Identity questions
    identity_questions = [
        'what is your name', 'what\'s your name', 'whats your name',
        'who are you', 'where are you from', 'where you from',
        'which company', 'what company', 'your name', 'tell me your name',
        'உன் பேர் என்ன', 'நீ யார்', 'எந்த நிறுவனம்'
    ]
    
    if any(q in response_lower for q in identity_questions):
        return True, 'identity'
    
    # CRITICAL: Exclude business/financial contexts FIRST
    business_terms = [
        'loan', 'lakh', 'lakhs', 'crore', 'crores', 'rupees', 'rs', 'inr',
        'amount', 'expecting', 'need', 'require', 'borrow', 'budget',
        'salary', 'income', 'emi', 'interest', 'rate', 'credit', 'payment',
        'bhk', 'property', 'apartment', 'flat', 'house', 'square feet', 'sqft',
        'checkup', 'consultation', 'appointment', 'health', 'medical', 'insurance',
        'application', 'eligible', 'document', 'apply', 'process',
        'கடன்', 'லட்சம்', 'சம்பளம்', 'சொத்து', 'வீடு', 'மருத்துவம்'
    ]
    
    if any(term in response_lower for term in business_terms):
        return False, None
    
    # Math questions
    math_indicators = ['what is', 'what\'s', 'whats', 'calculate', 'equals', 'என்ன']
    has_math_indicator = any(indicator in response_lower for indicator in math_indicators)
    has_numbers = any(char.isdigit() for char in response)
    has_operator = any(op in response for op in ['+', '-', '*', '/', 'x', '×', '÷'])
    
    if (has_math_indicator and has_numbers and has_operator):
        return True, 'math'
    
    if has_numbers and has_operator and len(response.split()) <= 5:
        return True, 'math'
    
    # General knowledge
    general_questions = [
        'who is', 'who was', 'what is the capital', 'when did', 'where is', 
        'how tall', 'what year', 'when was', 'who invented', 'what color',
        'which country', 'what happened', 'who won', 'how many',
        'யார்', 'எப்போது', 'எங்கே'
    ]
    
    if any(q in response_lower for q in general_questions):
        service_check_terms = ['loan', 'credit', 'bank', 'property', 'house', 'medical', 'health', 'checkup', 'apartment']
        if not any(term in response_lower for term in service_check_terms):
            return True, 'general'
    
    return False, None


class VoiceConversationSimulator:
    """Enhanced AI-powered voice conversation simulator with Tamil/Tanglish support"""
    
    def __init__(self, customer_name, phone_number, sector, language='en-IN'):
        self.customer_name = customer_name
        self.phone_number = phone_number
        self.sector = sector
        self.language = language
        self.conversation_log = []
        self.start_time = datetime.now()
        self.end_time = None
        self.customer_interest_level = 'Unknown'
        self.lead_score = 5
        self.next_action = 'None'
        self.action_assignee = 'None'
        self.call_status = 'In Progress'
        self.remarks = ''
        self.action_required = 'No'
        self.conversation_state = 'opening'
        self.total_interactions = 0
        self.application_initiated = False
        self.customer_preference = None
        self.disinterest_count = 0
        self.closing_sent = False
        
        self.questions_asked = []
        self.meaningful_responses_count = 0
        self.last_ai_message = ""
        self.explicit_confirmation_received = False
        self.consecutive_simple_acks = 0
        self.meeting_scheduled_with_time = False
        self.substantive_questions_asked = 0
        
        self.ai_service = TamilAIConversationService()
        
        self.customer_info = {
            'name': customer_name,
            'phone': phone_number,
            'sector': sector,
            'language': language
        }
    
    def get_opening_message(self):
        """Generate personalized AI opening message in selected language"""
        opening = self.ai_service.generate_opening_message(
            self.customer_info, 
            language=self.language
        )
        self.last_ai_message = opening
        self.conversation_log.append(f"AI Agent: {opening}")
        return opening
    
    def get_next_ai_response(self, customer_response):
        """Generate next AI response with IMMEDIATE end on meeting confirmation"""
        
        # STEP 1: Check if closing already sent
        if self.closing_sent:
            print(f"[DEBUG] ❌ Closing message already sent, ignoring response: {customer_response}")
            return None

        self.conversation_log.append(f"Customer: {customer_response}")
        self.total_interactions += 1
        
        # 🎯 STEP 2: CRITICAL FIX - Check if AI JUST confirmed meeting with closing phrase
        if self.meeting_scheduled_with_time and self.last_ai_message:
            print(f"[DEBUG] 🔍 Meeting already scheduled - checking if should end...")
            
            # Check if AI's LAST message had BOTH confirmation AND closing
            closing_with_confirmation = [
                'callback schedule pannitten', 'executive call pannuvanga',
                'have a great day', 'have a wonderful day', 'take care',
                'executive will call you', 'schedule pannitten'
            ]
            
            # If AI confirmed + said goodbye in LAST response, END IMMEDIATELY
            ai_confirmed_and_closed = any(phrase in self.last_ai_message.lower() for phrase in closing_with_confirmation)
            
            if ai_confirmed_and_closed:
                print(f"[DEBUG] 🎯 ✅ ENDING NOW: AI confirmed meeting and said goodbye")
                print(f"[DEBUG] Last AI message was: {self.last_ai_message}")
                self.end_time = datetime.now()
                self.closing_sent = True
                self.set_final_actions()
                return None  # Signal to end conversation immediately
        
        # STEP 3: Track substantive questions
        if self.total_interactions > 1 and '?' in self.last_ai_message:
            substantive_questions = [
                'what type', 'what service', 'which', 'when would', 'could you',
                'do you have', 'are you looking', 'what\'s your', 'what is your',
                'any specific', 'for yourself', 'what age', 'what concerns',
                'என்ன', 'எப்போது', 'எவ்வளவு'
            ]
            if any(q in self.last_ai_message.lower() for q in substantive_questions):
                self.substantive_questions_asked += 1
        
        # STEP 4: Check for explicit disinterest
        if self._check_for_explicit_disinterest(customer_response):
            self.end_time = datetime.now()
            self.customer_interest_level = 'Not Interested'
            
            closing_flows = get_conversation_flows_tamil()
            closing_message = closing_flows[self.sector]['closing']
            
            self.conversation_log.append(f"AI Agent: {closing_message}")
            self.closing_sent = True
            self.set_final_actions()
            return closing_message
        
        # Check for explicit goodbye
        if self._check_for_explicit_end(customer_response):
            self.end_time = datetime.now()
            
            closing_flows = get_conversation_flows_tamil()
            closing_message = closing_flows[self.sector]['closing']
            
            self.conversation_log.append(f"AI Agent: {closing_message}")
            self.closing_sent = True
            self.set_final_actions()
            return closing_message
        
        # Check for inconvenience/busy
        is_inconvenient = self._check_for_inconvenience(customer_response)
        
        if self._is_meaningful_response(customer_response):
            self.meaningful_responses_count += 1
        
        self._extract_customer_preference(customer_response)
        
        if is_inconvenient:
            self.end_time = datetime.now()
            self.customer_interest_level = 'Medium'
            closing_message = self._generate_follow_up_closing(customer_response)
            self.conversation_log.append(f"AI Agent: {closing_message}")
            self.closing_sent = True
            self.set_final_actions()
            return closing_message

        # Generate AI response with language support
        ai_result = self.ai_service.generate_response(
            customer_response=customer_response,
            conversation_history=self.conversation_log,
            customer_info=self.customer_info,
            conversation_state=self.conversation_state,
            customer_preference=self.customer_preference,
            language=self.language
        )
        
        ai_response = ai_result['ai_response']
        analysis = ai_result['analysis']
        
        self.last_ai_message = ai_response
        if '?' in ai_response:
            self.questions_asked.append(ai_response)
        
        # Check if meeting was scheduled in THIS response
        self._check_meeting_scheduled(ai_response, customer_response)
        
        self.customer_interest_level = analysis['interest_level']
        self.lead_score = analysis.get('lead_score', self.lead_score)
        
        self._update_conversation_state(analysis)
        should_end_conversation = self._should_end_conversation(analysis, customer_response)
        
        if should_end_conversation:
            self.end_time = datetime.now()
            
            closing_flows = get_conversation_flows_tamil()
            closing_message = closing_flows[self.sector]['closing']
            
            self.conversation_log.append(f"AI Agent: {closing_message}")
            self.closing_sent = True
            self.set_final_actions()
            return closing_message
        
        self.conversation_log.append(f"AI Agent: {ai_response}")
        return ai_response
    
    def _check_for_explicit_disinterest(self, customer_response):
        """Check if customer explicitly says they're not interested"""
        response_lower = customer_response.lower().strip()
        
        explicit_disinterest = [
            'not interested', "i'm not interested", "i am not interested",
            "not interest", "no interest", "no thanks", "no thank you",
            "don't want", "dont want", "do not want", "not for me",
            "never interested",
            'வேண்டாம்', 'தேவை இல்லை', 'விருப்பம் இல்லை',
            'vendam', 'venda', 'interest illa', 'venam'
        ]
        
        if any(phrase in response_lower for phrase in explicit_disinterest):
            if "not busy" in response_lower or "i'm not busy" in response_lower:
                return False
            return True
        
        return False
    
    def _check_for_explicit_end(self, customer_response):
        """Check if customer explicitly wants to end"""
        response_lower = customer_response.lower().strip()
        
        if response_lower in ['thank you', 'thanks', 'thank you.', 'thanks.', 'நன்றி', 'nandri']:
            return False
        
        end_phrases = [
            'bye', 'goodbye', 'good bye', 'thank you. bye', 'thanks. bye',
            'talk to you later', 'see you', 'talk later', 'speak later',
            'have a good day', 'bye bye',
            'போய் வாரேன்', 'பிறகு பேசலாம்', 'poitu varen', 'piragu pesalam'
        ]
        
        return any(phrase in response_lower for phrase in end_phrases)
    
    def _check_for_inconvenience(self, customer_response):
        """Check if customer is busy/not available"""
        response_lower = customer_response.lower().strip()
        
        if "not busy" in response_lower or "i'm not busy" in response_lower:
            return False
        
        inconvenience_phrases = [
            'busy', 'stressed', 'later', 'call me later', 'call later',
            'call me back', 'call back', 'not a good time', 'bad time',
            'not available', 'in a meeting', 'driving', 'at work', 'working',
            "can't talk", "cannot talk", 'call me tomorrow', 'call tomorrow',
            'maybe later', 'some other time', 'occupied', 'hectic',
            'வேலை', 'பிசி', 'பிறகு கால் பண்ணு', 'வேலையா இருக்கேன்',
            'busy-a irukken', 'work pannittu irukken', 'piragu call pannu'
        ]
        
        return any(phrase in response_lower for phrase in inconvenience_phrases)
    
    def _generate_follow_up_closing(self, customer_response):
        """Generate polite closing when customer is busy"""
        response_lower = customer_response.lower()
        
        if 'tomorrow' in response_lower or 'நாளை' in response_lower or 'nalaiku' in response_lower:
            follow_up_time = 'tomorrow' if self.language == 'en-US' else 'naalaikku' if self.language == 'en-IN' else 'நாளை'
        elif 'next week' in response_lower or 'அடுத்த வாரம்' in response_lower:
            follow_up_time = 'next week' if self.language == 'en-US' else 'aduththa week' if self.language == 'en-IN' else 'அடுத்த வாரம்'
        else:
            follow_up_time = 'at a better time' if self.language == 'en-US' else 'better time-la' if self.language == 'en-IN' else 'சிறந்த நேரத்தில்'
        
        if self.language == 'ta-IN':
            closings = {
                'banking': f"புரிகிறது, {self.customer_name}. {follow_up_time} அழைக்கிறேன். நன்றி!",
                'real_estate': f"பிரச்சனை இல்லை, {self.customer_name}! {follow_up_time} தொடர்பு கொள்கிறோம். நல்ல நாள்!",
                'medical': f"சரி, {self.customer_name}. {follow_up_time} அழைக்கிறேன். நலமாக இருங்கள்!"
            }
        elif self.language == 'en-IN':
            closings = {
                'banking': f"Puriyudhu, {self.customer_name}. {follow_up_time} call pannuren. Thank you!",
                'real_estate': f"Problem illa, {self.customer_name}! {follow_up_time} contact pannurom. Have a great day!",
                'medical': f"Sari, {self.customer_name}. {follow_up_time} call pannuren. Take care!"
            }
        else:
            closings = {
                'banking': f"I understand, {self.customer_name}. I'll call you {follow_up_time}. Thank you!",
                'real_estate': f"No problem, {self.customer_name}! I'll reach out {follow_up_time}. Have a great day!",
                'medical': f"Of course, {self.customer_name}. I'll contact you {follow_up_time}. Take care!"
            }
        
        return closings.get(self.sector, f"I understand. I'll call you {follow_up_time}. Thank you!")
    
    def _is_meaningful_response(self, response):
        response_lower = response.lower().strip()
        simple_affirmations = ['yes', 'yeah', 'ok', 'okay', 'sure', 'yep', 'no', 'nope', 'ஆமாம்', 'சரி', 'aam', 'sari']
        if response_lower in simple_affirmations:
            return False
        if len(response.split()) >= 3:
            return True
        if any(char.isdigit() for char in response):
            return True
        return False
    
    def _extract_customer_preference(self, response):
        response_lower = response.lower()
        
        if "not busy" not in response_lower and "i'm not busy" not in response_lower:
            follow_up_keywords = ['call me tomorrow', 'call tomorrow', 'tomorrow', 'later', 'busy', 'stressed', 'நாளை', 'பிறகு']
            if any(keyword in response_lower for keyword in follow_up_keywords):
                self.customer_preference = 'follow_up_requested'
        
        if self.sector == 'banking':
            if any(word in response_lower for word in ['credit card', 'கிரெடிட் கார்டு', 'card']):
                self.customer_preference = 'credit card'
            elif any(word in response_lower for word in ['personal loan', 'loan', 'கடன்']):
                self.customer_preference = 'personal loan'
        elif self.sector == 'real_estate':
            if '1 bhk' in response_lower or '1bhk' in response_lower:
                self.customer_preference = '1 BHK'
            elif '2 bhk' in response_lower or '2bhk' in response_lower:
                self.customer_preference = '2 BHK'
            elif '3 bhk' in response_lower or '3bhk' in response_lower:
                self.customer_preference = '3 BHK'
        elif self.sector == 'medical':
            if any(word in response_lower for word in ['health checkup', 'checkup', 'பரிசோதனை']):
                self.customer_preference = 'health checkup'
            elif any(word in response_lower for word in ['consultation', 'ஆலோசனை']):
                self.customer_preference = 'medical consultation'
    
    def _check_meeting_scheduled(self, ai_response, customer_response):
        """Check if meeting was scheduled in THIS response"""
        ai_lower = ai_response.lower()
        customer_lower = customer_response.lower()
        
        # Tanglish/Tamil/English scheduling confirmations
        scheduling_confirmations = [
            'callback schedule pannitten', 'schedule pannitten', 'fix pannitten',
            'scheduled the call', 'scheduled a callback', 'scheduled for tomorrow',
            'appointment is scheduled', 'i\'ve scheduled', 'meeting is set',
            'we\'re all set', 'callback for you tomorrow', 'i have scheduled',
            'scheduled your', 'booked for', 'appointment for', 'call for you',
            'அழைப்பு திட்டமிட்டேன்', 'சந்திப்பு நிச்சயிக்கப்பட்டது'
        ]
        
        # Time indicators including specific times
        time_indicators = [
            '10 am', '11 am', '2 pm', '3 pm', '4 pm', '5 pm', '8 am', '9 am',
            'morning', 'afternoon', 'evening', 'naalaikku', 'nallaiku',
            'tomorrow', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday',
            'this week', 'next week', 'weekend',
            'காலை', 'மதியம்', 'மாலை', 'நாளை', 'எட்டு மணி'
        ]
        
        has_scheduling = any(phrase in ai_lower for phrase in scheduling_confirmations)
        has_time = any(time in customer_lower for time in time_indicators) or any(time in ai_lower for time in time_indicators)
        
        # Check for closing phrases that indicate meeting is FULLY confirmed
        closing_confirmations = [
            'executive call pannuvanga', 'executive will call', 
            'have a great day', 'have a wonderful day', 'take care'
        ]
        has_closing = any(phrase in ai_lower for phrase in closing_confirmations)
        
        # Only mark as scheduled if we have ALL three: scheduling phrase + time + closing
        if has_scheduling and has_time and has_closing:
            self.meeting_scheduled_with_time = True
            self.application_initiated = True
            print(f"[DEBUG] ✅ Meeting FULLY scheduled with closing: {ai_response[:80]}...")
    
    def _update_conversation_state(self, analysis):
        """Update conversation state based on AI analysis"""
        interest_level = analysis.get('interest_level', 'Unknown')
        if interest_level == 'High':
            self.conversation_state = 'interested'
        elif interest_level == 'Not Interested':
            self.conversation_state = 'not_interested'
        elif interest_level in ['Low', 'Medium']:
            self.conversation_state = 'exploring'
        elif self.customer_preference:
            self.conversation_state = 'interested'
    
    def _should_end_conversation(self, analysis, customer_response):
        """Determine if conversation should end"""
        if self.closing_sent:
            return True
        
        min_interactions = 6
        min_substantive_questions = 2
        
        if self.total_interactions < min_interactions:
            return False
        
        if self.sector == 'medical' and self.substantive_questions_asked < min_substantive_questions:
            return False
        
        # CRITICAL: If meeting scheduled with time AND AI confirmed it, END NOW
        if self.meeting_scheduled_with_time:
            closing_phrases = ['executive call pannuvanga', 'have a great day', 
                             'have a wonderful day', 'take care']
            if any(phrase in self.last_ai_message.lower() for phrase in closing_phrases):
                print(f"[DEBUG] ✅ Ending: Meeting scheduled and confirmed with closing")
                return True
        
        if '?' in self.last_ai_message:
            return False
        
        if not analysis.get('continue_conversation', True):
            end_reason = analysis.get('end_reason', '')
            if end_reason in ['explicit_goodbye', 'action_confirmed_with_details', 'repeated_not_interested', 'meeting_scheduled']:
                return True
        
        if self.total_interactions >= 20 and self.meaningful_responses_count < 3:
            return True
        
        if self.total_interactions >= 30:
            return True
        
        return False
    
    def set_final_actions(self):
        """Set final actions based on conversation outcome"""
        if self.meeting_scheduled_with_time or (self.application_initiated and self.explicit_confirmation_received):
            self.action_required = 'Yes'
            product = self.customer_preference or 'service'
            if self.sector == 'medical':
                self.next_action = f"Schedule {product.title()} Appointment - CONFIRMED"
            else:
                self.next_action = f"Process {product.title()} Application/Booking - MEETING SCHEDULED"
            self.action_assignee = 'Application Team'
            self.remarks = f"Customer {self.customer_name} scheduled {'appointment' if self.sector == 'medical' else 'meeting'}. Follow up as scheduled."
        elif self.customer_preference == 'follow_up_requested':
            self.action_required = 'Yes'
            self.next_action = 'Follow-up Call Tomorrow'
            self.action_assignee = 'To the Agent'
            self.remarks = f"Customer {self.customer_name} was busy and requested follow-up."
        elif self.customer_interest_level == 'High' or self.meaningful_responses_count >= 3:
            self.action_required = 'Yes'
            self._set_high_interest_actions()
        elif self.customer_interest_level == 'Medium' or self.meaningful_responses_count >= 1:
            self.action_required = 'Yes'
            self.next_action = 'Follow-up Call Tomorrow'
            self.action_assignee = 'To the Agent'
            self.remarks = f"Customer {self.customer_name} showed moderate interest."
        elif self.customer_interest_level == 'Low':
            self.action_required = 'Yes'
            self.next_action = 'Follow-up Call in 2 weeks'
            self.action_assignee = 'To the Agent'
            self.remarks = f"Customer {self.customer_name} showed minimal interest."
        elif self.customer_interest_level == 'Not Interested':
            self.action_required = 'No'
            self.next_action = 'Mark as Do Not Call'
            self.action_assignee = 'System'
            self.remarks = f"Customer {self.customer_name} not interested."
        else:
            self.action_required = 'Yes'
            self.next_action = 'Follow-up Call in 1 week'
            self.action_assignee = 'To the Agent'
            self.remarks = f"Conversation with {self.customer_name} was inconclusive."
        
        conversation_duration = (self.end_time - self.start_time).total_seconds() / 60 if self.end_time else 0
        self.remarks += f" Duration: {conversation_duration:.1f}min. Interactions: {self.total_interactions}."
    
    def _set_high_interest_actions(self):
        """Set actions for high-interest customers"""
        if self.sector == 'banking':
            if self.customer_preference:
                self.next_action = f'Send {self.customer_preference.title()} Application Link'
                self.remarks = f"Customer interested in {self.customer_preference}."
            else:
                self.next_action = 'Schedule Callback for Details'
                self.remarks = f"Customer interested. Schedule callback."
        elif self.sector == 'real_estate':
            if self.customer_preference:
                self.next_action = 'Schedule Site Visit This Weekend'
                self.remarks = f"Customer interested in {self.customer_preference}."
            else:
                self.next_action = 'Send Brochures & Schedule Call'
                self.remarks = f"Customer interested. Send materials."
        elif self.sector == 'medical':
            self.next_action = 'Schedule Consultation This Week'
            self.remarks = f"Customer needs health services."
        self.action_assignee = 'To the Agent'


@app.route('/')
def index():
    """Serve the main HTML page"""
    return render_template('index.html')


@app.route('/api/start_conversation', methods=['POST'])
def start_conversation():
    """Initialize a new conversation session with language support"""
    try:
        data = request.get_json()
        customer_name = data.get('customerName')
        phone_number = data.get('phoneNumber') 
        sector = data.get('sector')
        language = data.get('language', 'en-IN')
        
        if not all([customer_name, phone_number, sector]):
            return jsonify({
                'success': False,
                'error': 'Missing required fields'
            }), 400
        
        if not os.getenv('OPENAI_API_KEY'):
            return jsonify({
                'success': False,
                'error': 'No OpenAI API key configured. Please set OPENAI_API_KEY in your .env file.'
            }), 500
        
        conversation_id = str(uuid.uuid4())
        simulator = VoiceConversationSimulator(customer_name, phone_number, sector, language)
        active_conversations[conversation_id] = simulator
        
        try:
            opening_message = simulator.get_opening_message()
        except Exception as e:
            print(f"Error generating AI opening message: {e}")
            if language == 'ta-IN':
                opening_message = f"வணக்கம் {customer_name}! {sector} சேவைகள் பற்றிய அழைப்பு இது."
            elif language == 'en-IN':
                opening_message = f"Vanakkam {customer_name}! {sector} services pathi pesalam."
            else:
                opening_message = f"Hello {customer_name}! This is a call regarding our {sector} services."
        
        print(f"[START] Customer: {customer_name}, Sector: {sector}, Language: {language}")
        
        return jsonify({
            'success': True,
            'conversation_id': conversation_id,
            'opening_message': opening_message,
            'customer_info': {
                'name': customer_name,
                'phone': phone_number,
                'sector': sector.replace('_', ' ').title(),
                'language': language
            }
        })
        
    except Exception as e:
        print(f"Error in start_conversation: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/process_response', methods=['POST'])
def process_response():
    """Process customer response"""
    try:
        data = request.get_json()
        conversation_id = data.get('conversation_id')
        customer_response = data.get('customer_response')
        language = data.get('language', 'en-IN')
        
        if conversation_id not in active_conversations:
            return jsonify({
                'success': False,
                'error': 'Conversation not found'
            }), 404
        
        simulator = active_conversations[conversation_id]
        
        is_off_topic, question_type = is_off_topic_question(customer_response)
        
        if is_off_topic:
            print(f"[PROCESS] Off-topic {question_type} - AI will answer and redirect")
        
        try:
            ai_response = simulator.get_next_ai_response(customer_response)
            
            # If ai_response is None, conversation has ended
            if simulator.closing_sent or ai_response is None:
                print(f"[PROCESS] ✅ Conversation ended")
                
                return jsonify({
                    'success': True,
                    'ai_response': ai_response,
                    'conversation_ended': True,
                    'conversation_state': {
                        'interest_level': simulator.customer_interest_level,
                        'lead_score': simulator.lead_score,
                        'next_action': simulator.next_action,
                        'duration': calculate_duration(simulator.start_time, simulator.end_time),
                        'total_interactions': simulator.total_interactions
                    }
                })
        except Exception as e:
            print(f"Error generating AI response: {e}")
            if language == 'ta-IN':
                ai_response = "உங்கள் நேரத்திற்கு நன்றி! மீண்டும் தொடர்பு கொள்வோம்."
            elif language == 'en-IN':
                ai_response = "Ungaloda time-ku romba nandri! Marupadiyum pesalam."
            else:
                ai_response = "Thank you for your time! We'll be in touch."
            
            simulator.end_time = datetime.now()
            simulator.closing_sent = True
            simulator.set_final_actions()
        
        duration = calculate_duration(simulator.start_time, simulator.end_time)
        
        return jsonify({
            'success': True,
            'ai_response': ai_response,
            'conversation_ended': simulator.closing_sent,
            'conversation_state': {
                'interest_level': simulator.customer_interest_level,
                'lead_score': simulator.lead_score,
                'next_action': simulator.next_action,
                'duration': duration,
                'total_interactions': simulator.total_interactions,
                'current_stage': getattr(simulator, 'conversation_state', 'unknown'),
                'language': language
            }
        })
        
    except Exception as e:
        print(f"Error in process_response: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
        
        
@app.route('/api/generate_speech', methods=['POST'])
def generate_speech():
    """Generate speech using ElevenLabs"""
    try:
        data = request.get_json()
        text = data.get('text')
        # Use 'en-IN' as the default language if not specified
        language = data.get('language', 'en-IN')
        
        if not text:
            return jsonify({
                'success': False,
                'error': 'No text provided'
            }), 400
        
        # Generate audio with ElevenLabs
        # NOTE: elevenlabs_service must be initialized globally (see Step 1.1)
        audio_base64 = elevenlabs_service.generate_speech(text, language)
        
        if audio_base64:
            return jsonify({
                'success': True,
                'audio': audio_base64,
                'format': 'mp3'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to generate speech'
            }), 500
            
    except Exception as e:
        print(f"Error in generate_speech: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500       


@app.route('/api/end_conversation', methods=['POST'])
def end_conversation():
    """End conversation and get comprehensive results"""
    try:
        data = request.get_json()
        conversation_id = data.get('conversation_id')
        
        if conversation_id not in active_conversations:
            return jsonify({
                'success': False,
                'message': 'Conversation not found'
            }), 404
        
        simulator = active_conversations[conversation_id]
        
        if not simulator.end_time:
            simulator.end_time = datetime.now()
        if not simulator.closing_sent:
            closing_flows = get_conversation_flows_tamil()
            closing_message = closing_flows[simulator.sector]['closing']
            
            simulator.conversation_log.append(f"AI Agent: {closing_message}")
            simulator.closing_sent = True
            simulator.set_final_actions()
        
        duration = calculate_duration(simulator.start_time, simulator.end_time)
        
        results = {
            'customer_name': simulator.customer_name,
            'phone_number': simulator.phone_number,
            'sector': simulator.sector.replace('_', ' ').title(),
            'language': simulator.language,
            'duration': duration,
            'interest_level': simulator.customer_interest_level,
            'lead_score': simulator.lead_score,
            'next_action': simulator.next_action,
            'action_assignee': simulator.action_assignee,
            'action_required': simulator.action_required,
            'call_status': 'Completed',
            'conversation_log': simulator.conversation_log,
            'remarks': simulator.remarks,
            'start_time': simulator.start_time.strftime("%H:%M:%S"),
            'end_time': simulator.end_time.strftime("%H:%M:%S"),
        }
        
        conversation_data = {
            'Conversation ID': conversation_id,
            'Date': datetime.now().strftime("%Y-%m-%d"),
            'Time Start': simulator.start_time.strftime("%H:%M:%S"),
            'Time End': simulator.end_time.strftime("%H:%M:%S"),
            'Duration (MM:SS)': duration,
            'Duration (Minutes)': round((simulator.end_time - simulator.start_time).total_seconds() / 60, 2),
            'Customer Name': simulator.customer_name,
            'Phone Number': simulator.phone_number,
            'Sector': simulator.sector,
            'Agent Name': simulator.ai_service.agent_personas[simulator.sector]['name'],
            'Language': simulator.language,
            'Call Status': 'Completed',
            'Total Interactions': simulator.total_interactions,
            'Interest Level': simulator.customer_interest_level,
            'Lead Score (1-10)': simulator.lead_score,
            'Action Required': simulator.action_required,
            'Next Action': simulator.next_action,
            'Action Assignee': simulator.action_assignee,
            'Conversation Summary': simulator.remarks,
            'Customer Responses Count': len([l for l in simulator.conversation_log if l.startswith('Customer:')]),
            'AI Responses Count': len([l for l in simulator.conversation_log if l.startswith('AI Agent:')]),
            'Conversation Stage Reached': simulator.conversation_state,
            'Information Gathered': simulator.customer_preference or 'N/A',
            'Full Conversation Log': '\n'.join(simulator.conversation_log)
        }

        append_conversation_to_excel(conversation_data)

        return jsonify({
            'success': True,
            'results': results
        })

    except Exception as e:
        print(f"❌ Error in end_conversation: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    ai_status = "Available" if os.getenv('OPENAI_API_KEY') else "Not Configured"
    
    return jsonify({
        'status': 'healthy',
        'active_conversations': len(active_conversations),
        'ai_service': ai_status,
        'excel_file': EXCEL_FILE_PATH,
        'excel_exists': os.path.exists(EXCEL_FILE_PATH),
        'features': [
            'Tamil (தமிழ்) Support',
            'Tanglish (Tamil-English Mix) Support',
            'English Support',
            'Multi-language Speech Recognition',
            'Multi-language Text-to-Speech',
            'Immediate Conversation End on Meeting Confirmation',
            'Interruption Detection',
            'Excel Logging'
        ],
        'supported_languages': {
            'ta-IN': 'Pure Tamil (தமிழ்)',
            'en-IN': 'Tanglish (Tamil-English Mix)',
            'en-US': 'English'
        }
    })


def calculate_duration(start_time, end_time):
    """Calculate conversation duration"""
    if not end_time:
        return "00:00"
    
    duration_seconds = (end_time - start_time).total_seconds()
    minutes = int(duration_seconds // 60)
    seconds = int(duration_seconds % 60)
    return f"{minutes:02d}:{seconds:02d}"


if __name__ == '__main__':
    initialize_excel_file()
    
    api_key = os.getenv('OPENAI_API_KEY')
    if api_key:
        print("✅ OpenAI API configured")
    else:
        print("❌ No OpenAI API key - set OPENAI_API_KEY in .env")
    
    os.makedirs('templates', exist_ok=True)
    
    print("🚀 AI Voice Conversation Simulator - TAMIL/TANGLISH SUPPORT")
    print("✨ Features:")
    print("   ✓ Tamil (தமிழ்) - Pure Tamil responses")
    print("   ✓ Tanglish - Natural Tamil-English mix (RECOMMENDED)")
    print("   ✓ English - Full English support")
    print("   ✓ IMMEDIATE END on Meeting Confirmation")
    print("   ✓ Multi-language Speech Recognition")
    print("   ✓ 12-Level Echo Detection System")
    print(f"📊 Excel: {os.path.abspath(EXCEL_FILE_PATH)}")
    print("🌐 URL: http://localhost:5000")
    print()
    
    app.run(debug=False, host='0.0.0.0', port=5000)