from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, AIMessage, SystemMessage
from django.conf import settings
import os
from rest_framework.exceptions import APIException
from typing import List, Dict, Optional

app_env = settings.APP_ENVIRONMENT


class ChatService:
    gemini_pro = "gemini-1.5-pro"
    gemini_1_5_flash = "gemini-1.5-flash"
    llama3_8b_8192 = "llama3-8b-8192"
    llama3_70b_8192 = "llama3-70b-8192"
    llama_3_3_70b_versatile = "llama-3.3-70b-versatile"
    llama_3_1_8_b_instant = "llama-3.1-8b-instant"
    mixtral_8x7b_32768 = "mixtral-8x7b-32768"
    GEMINI_MODELS = [gemini_pro, gemini_1_5_flash]
    GROQ_MODELS = [llama3_8b_8192, llama3_70b_8192, mixtral_8x7b_32768, llama_3_3_70b_versatile, llama_3_1_8_b_instant]

    CHAT_MODELS = [
        *GEMINI_MODELS,
        *GROQ_MODELS
    ]

    def __init__(self):
        self.gemini = ChatGoogleGenerativeAI if os.getenv('GEMINI_API_KEY') else None
        self.groq = ChatGroq if os.getenv('GROQ_API_KEY') else None


    def format_history(self, history: List[Dict]) -> Dict:
        try:
            formatted = []
            for msg in history:
                if msg['role'] == 'user':
                    formatted.append(HumanMessage(content=msg['message']))
                elif msg['role'] == 'model':
                    formatted.append(AIMessage(content=msg['message']))
                elif msg['role'] == 'system':
                    formatted.append(SystemMessage(content=msg['message']))
            return {
                'success': True,
                'message': 'History formatted successfully',
                'data': formatted
            }
        except Exception as e:
            if app_env == 'development':
                print(f"Error formatting history: {str(e)}")
            return {
                'success': False,
                'message': f'Error formatting history: {str(e)}',
                'data': None
            }

    async def send_chat(
            self,
            message: str,
            model_type: str,
            history: List[Dict] = [],
            use_embedded_data: bool = False,
            embedded_context: Optional[str] = None
    ):
        try:
            if use_embedded_data and embedded_context:
                history.insert(0, {
                    'role': 'system',
                    'message': f"Here is some relevant context:\n{embedded_context}"
                })
                if app_env == 'development':
                    print(f"Using embedded history: {history}")

            formatted_history_response = self.format_history(history)
            if not formatted_history_response['success']:
                return formatted_history_response

            formatted_history = formatted_history_response['data']

            if model_type in self.GEMINI_MODELS and self.gemini:
                if app_env == 'development':
                    print(f"Using Gemini model: {model_type}")
                model = self.gemini(model=model_type, temperature=0.7)
                response = await model.agenerate([HumanMessage(content=message)])
                return {
                    'success': True,
                    'message': 'Chat processed successfully',
                    'data': {
                        'role': 'model',
                        'message': response.generations[0][0].text,
                        'model_type': model_type
                    }
                }

            elif model_type in self.GROQ_MODELS and self.groq:
                if app_env == 'development':
                    print(f"Using Groq model: {model_type}")
                model = self.groq(model_name=model_type, temperature=0.7)
                messages = formatted_history + [HumanMessage(content=message)]
                if app_env == 'development':
                    print(f"Messages for Groq model: {messages}")
                response = await model.agenerate([messages])  # Note: using agenerate with list of messages
                if app_env == 'development':
                    print(f"Response from Groq model: {response}")

                # Extract the message content from the response
                generation = response.generations[0][0]
                if isinstance(generation, tuple):
                    # If it's a tuple, we'll take the first element that has text content
                    ai_text = next((item.text for item in generation if hasattr(item, 'text')), str(generation[0]))
                else:
                    # Otherwise try to get text attribute or string representation
                    ai_text = getattr(generation, 'text', str(generation))

                return {
                    'success': True,
                    'message': 'Chat processed successfully',
                    'data': {
                        'role': 'model',
                        'message': ai_text,
                        'model_type': model_type
                    }
                }

            else:
                return {
                    'success': False,
                    'message': f'Unsupported model type: {model_type}',
                    'data': None
                }

        except Exception as e:
            if app_env == 'development':
                print(f"Error in send_chat: {str(e)}")
            return {
                'success': False,
                'message': f'Error in send_chat: {str(e)}',
                'data': None
            }

    async def generate_chat_title(
            self,
            message: str,
            model_type: str,
            history: List[Dict] = []
    ):
        try:
            history.insert(0, {
                'role': 'system',
                'message': f"Based on the message, generate a concise and descriptive title (maximum 6 words) that captures the main topic or intent. Focus on the key subject matter rather than generic descriptions:\n{message}"
            })

            formatted_history_response = self.format_history(history)
            if not formatted_history_response['success']:
                return formatted_history_response

            formatted_history = formatted_history_response['data']
            if app_env == 'development':
                print(f"Using model: {model_type}")
            model = self.groq(model_name=model_type, temperature=0.7)
            messages = formatted_history + [HumanMessage(content=message)]
            if app_env == 'development':
                print(f"Messages for model: {messages}")
            response = await model.agenerate([messages])  # Note: using agenerate with list of messages
            if app_env == 'development':
                print(f"Response from model: {response}")

            # Extract the message content from the response
            generation = response.generations[0][0]
            if isinstance(generation, tuple):
                # If it's a tuple, we'll take the first element that has text content
                ai_text = next((item.text for item in generation if hasattr(item, 'text')), str(generation[0]))
            else:
                # Otherwise try to get text attribute or string representation
                ai_text = getattr(generation, 'text', str(generation))

            return {
                'success': True,
                'message': 'Chat Title processed successfully',
                'data': {
                    'role': 'model',
                    'message': ai_text,
                    'model_type': model_type
                }
            }

        except Exception as e:
            if app_env == 'development':
                print(f"Error in generate_chat_title: {str(e)}")
            return {
                'success': False,
                'message': f'Error in send_chat: {str(e)}',
                'data': None
            }


