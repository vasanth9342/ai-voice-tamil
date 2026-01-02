def get_conversation_flows_tamil():
    """Tamil/Tanglish conversation flows for each sector - IMPROVED"""
    return {
        'banking': {
            # IMPROVED: Better Tanglish pronunciation
            'opening': "Vanakkam! Naan Sarah, SDFC Bank-la irundhu pesurom. Engalukku personal loan mattum credit card-ku romba nalla interest rates irukku. Ungalukku interest irukka?",
            'interested': [
                "Super! Ungalukku enna venum - personal loan-a illa credit card-a?",
                "Ungaloda monthly salary evlo irukku?",
                "Ippo neenga edhavathu existing loan EMI katturengala?",
                "Ungaloda profile romba nalladu. Exact details check pannalam-a?"
            ],
            'not_interested': [
                "Puriyudhu. Poradhukkulla, ungalukku therinja yaravathu loan-a venum-nu irundhaa sollungalen?",
                "Sari, eppo marupadiyum call pannalam? Better time sollungalen?"
            ],
            'closing': "Romba nandri ungaloda time-ku! Next steps pathi pesurom. Have a great day!"
        },
        'real_estate': {
            'opening': "Vanakkam! Naan Ankita, City Developers-la irundhu. Engalukku ECR Road Chennai-la 1BHK, 2BHK, 3BHK apartments irukku, 43 lakhs-la start aaguthu. Ungalukku interest irukka?",
            'interested': [
                "Nalla vishayam! Ungalukku enna maadiri property venum - 1BHK, 2BHK illa 3BHK?",
                "Ungaloda budget range enna property-ku?",
                "Weekend-la site visit schedule pannalam-a?",
                "Perfect! Ungaloda budget-ku nalla options irukku. Eppo site paakka varalam?"
            ],
            'not_interested': [
                "Paravala! Chennai-la property vaanganum-nu yaravathu friends illa family iruppangala?",
                "Future-la vaanga plan irukka? New launches pathi updates send pannalam."
            ],
            'closing': "Ungaloda interest-ku nandri! Engaloda properties kaatturradhu-ku wait panrom. Have a great day!"
        },
        'medical': {
            'opening': "Vanakkam! Naan Lisa, City Medical Center-la irundhu. Health checkup packages mattum medical consultation services pathi solluradhukkaga call panrom. Ippo pesuradhu convenient-a irukka?",
            'interested': [
                "Romba nalladu! Neenga routine checkup-a venum illa specific consultation-a?",
                "Health insurance irukka ungalukku? Adha verify pannalam.",
                "Idhu yaarukku - ungalukka illa family members-kka?",
                "Ungaloda requirements-ku best package recommend pannalam. Appointment schedule pannalam-a?"
            ],
            'not_interested': [
                "Puriyudhu. Aana health romba important. Ungalukku benefit pannakoodiya yaravathu theriyuma?",
                "Annual checkup-ku later call back pannattuma?"
            ],
            'closing': "Engaloda health services consider pannadhukku nandri. Follow up pannurom madhiri. Take care!"
        }
    }