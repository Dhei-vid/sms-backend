from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .models import Chat, Message
from .serializers import ChatSerializer, MessageSerializer, ChatRequestSerializer
from .services.embedding_service import EmbeddingService
from .services.chat_service import ChatService
import os
from django.conf import settings
from django.utils import timezone
from asgiref.sync import sync_to_async
from api.helpers import ApiResponse  # AsyncJWTAuthentication
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.generics import ListCreateAPIView
from api.pagination import CustomPagination
from ulid import ULID
from adrf.views import APIView as AsyncAPIView
from users.models import CustomUser
import uuid

allow_embedding = settings.ALLOW_EMBEDDING
app_env = settings.APP_ENVIRONMENT

if allow_embedding:
    embedding_service = EmbeddingService()
chat_service = ChatService()


class ChatView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChatSerializer
    pagination_class = CustomPagination

    # def get(self, request):
    #     try:
    #         user = request.user
    #         chats = Chat.objects.filter(participants=user).order_by('-updated_at')
    #         serializer = ChatSerializer(chats, many=True)
    #
    #         return ApiResponse.success(
    #             message=f'Found {len(chats)} chats',
    #             data=serializer.data
    #         )
    #     except Exception as e:
    #         return ApiResponse.error(
    #             error=str(e),
    #             http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
    #         )

    def get_queryset(self):
        return Chat.objects.filter(participants=self.request.user).order_by('-updated_at')

    def list(self, request, *args, **kwargs):
        try:
            queryset = self.get_queryset()

            if '_all' in request.query_params:
                serializer = self.get_serializer(queryset, many=True)
                return ApiResponse.success(
                    data=serializer.data,
                    message=f'Found {len(queryset)} chats'
                )

            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = self.get_serializer(page, many=True)
                return self.get_paginated_response(serializer.data)

            serializer = self.get_serializer(queryset, many=True)
            return ApiResponse.success(
                data={'data': serializer.data},
                message=f'Found {len(queryset)} chats'
            )

        except Exception as error:
            return ApiResponse.error(
                error=str(error),
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    # def post(self, request):
    #     serializer = ChatRequestSerializer(data=request.data)
    #     user = request.user
    #     if serializer.is_valid():
    #         data = serializer.validated_data
    #         chat_id = data.get('id')
    #         chat_title = data.get('title')
    #         model_type = data.get('model_type')
    #         use_embedded_data = data.get('use_embedded_data')
    #         message = data['message']
    #         save_chat = data.get('save_chat')
    #         user_role = 'user'
    #
    #         if chat_id:
    #             print("If Entered")
    #             chat = Chat.objects.get(id=str(chat_id).upper(), participants=user)
    #         else:
    #             chat = Chat.objects.create(title=chat_title, creator_id=user.id)
    #             chat.participants.add(user)
    #
    #         try:
    #             # embedded_context = None
    #             # if use_embedded_data:
    #             #     similar_docs = embedding_service.similarity_search(message)
    #             #     if similar_docs['success']:
    #             #         embedded_context = similar_docs['data'][0]['content']
    #
    #             history_messages = Message.objects.filter(chat=chat).order_by('created_at')
    #             history = [
    #                 {
    #                     'role': user_role,
    #                     'message': message,
    #                     'model_type': model_type
    #                 }
    #                 for msg in history_messages
    #             ]
    #
    #             user_message = Message.objects.create(
    #                 chat=chat,
    #                 sender=user,
    #                 content=message,
    #                 role=user_role,
    #                 model_type=model_type
    #             )
    #
    #             # ai_response = chat_service.send_chat(
    #             #     message=message,
    #             #     model_type=model_type,
    #             #     history=history,
    #             #     use_embedded_data=use_embedded_data,
    #             #     embedded_context= embedded_context
    #             # )
    #
    #             # if not ai_response['success']:
    #             #     raise Exception(ai_response['message'])
    #             #
    #             # ai_message = Message.objects.create(
    #             #     chat=chat,
    #             #     sender=None,
    #             #     content=ai_response['data']['message'],
    #             #     role=ai_response['data']['role'],
    #             #     model_type=ai_response['data']['model_type']
    #             # )
    #
    #             if history_messages.count() == 0:
    #                 chat.title = f"{chat_title} - {timezone.now().strftime('%Y-%m-%d')}-{timezone.now().strftime('%H:%M:%S')}"
    #             # chat.messages = [ai_message, user_message, *history_messages]
    #             chat.save()
    #             # chat.messages = [user_message, *history_messages]
    #
    #             serializer = ChatSerializer(chat)
    #             # return ApiResponse.success(
    #             #     message='Chat processed successfully',
    #             #     data=serializer.data
    #             # )
    #             return ApiResponse.success(
    #                 message='Chat processed successfully',
    #                 data=serializer.data
    #             )
    #
    #         except Exception as e:
    #             return ApiResponse.error(
    #                 error=str(e),
    #                 http_data=None,
    #                 http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
    #             )


class ChatPostView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    async def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        if app_env  == 'development':
            print(f"Request Data: {request.data}")
        user = request.user
        if serializer.is_valid():
            data = serializer.validated_data
            chat_id = data.get('id')
            chat_title = data.get('title')
            model_type = data.get('model_type')
            use_embedded_data = data.get('use_embedded_data')
            message = data['message']
            save_chat = data.get('save_chat', False)
            request_history = data.get('history', [])
            user_role = 'user'
            ai_user = None

            try:
                if not chat_title:
                    # Get AI Title response
                    ai_title_response = await chat_service.generate_chat_title(
                        message=message,
                        model_type=chat_service.llama_3_1_8_b_instant
                    )
                    if app_env == 'development':
                        print(f"AI Title Response: {ai_title_response}")

                    if not ai_title_response['success']:
                        raise Exception(ai_title_response['message'])
                    # return ApiResponse.error(error='Title cannot be empty', http_status=status.HTTP_400_BAD_REQUEST)
                    if app_env == 'development':
                        print(f"Chat Title Response: {ai_title_response}")
                    response_title = ai_title_response['data']['message']
                    if app_env == 'development':
                        print(f"Chat Response Title: {response_title}")
                    chat_title =  f"{response_title.strip('"\\')} - {timezone.now().strftime('%Y-%m-%d')}-{timezone.now().strftime('%H:%M:%S')}"
                    if app_env == 'development':
                        print(f"Chat Title: {chat_title}")

                # Handle chat and history based on save_chat flag
                if save_chat:
                    # Create or retrieve chat
                    if chat_id:
                        chat = await sync_to_async(Chat.objects.get)(id=str(chat_id).upper(), participants=user)
                        if app_env == 'development':
                            print(f"Chat ID Found: {chat}")
                    else:
                        chat = await sync_to_async(Chat.objects.create)(title=chat_title, creator_id=user.id)
                        await sync_to_async(chat.participants.add)(user)
                        if app_env == 'development':
                            print(f"Chat ID Not Found: {chat}")

                    # Get history from database
                    history_messages = await sync_to_async(list)(
                        Message.objects.filter(chat=chat).order_by('created_at'))
                    if app_env == 'development':
                        print(f"History Messages: {history_messages}")
                    history = [
                        {
                            'role': msg.role,
                            'message': msg.content,
                            'model_type': msg.model_type
                        }
                        for msg in history_messages
                    ]
                else:
                    # Use history from request body
                    history = request_history
                    chat = None
                    history_messages = []

                if app_env == 'development':
                    print(f"History: {history}")

                # Get AI user
                if model_type in chat_service.GEMINI_MODELS and chat_service.gemini:
                    ai_user = await sync_to_async(CustomUser.objects.get)(username="gemini")
                    if app_env == 'development':
                        print(f"Gemini User: {ai_user}")
                elif model_type in chat_service.GROQ_MODELS and chat_service.groq:
                    ai_user = await sync_to_async(CustomUser.objects.get)(username="groq")
                    if app_env == 'development':
                        print(f"Groq User: {ai_user}")
                else:
                    if app_env == 'development':
                        print("No AI User Found for the specified model type")
                    raise Exception("Model User Not Found")

                if save_chat and chat:
                    # Add AI user to participants if saving
                    is_participant = await sync_to_async(chat.participants.filter(id=ai_user.id).exists)()
                    if not is_participant:
                        if app_env == 'development':
                            print(f"Adding AI user {ai_user.username} to chat participants")
                        await sync_to_async(chat.participants.add)(ai_user)

                    # Create user message
                    user_message = await sync_to_async(Message.objects.create)(
                        chat=chat,
                        sender=user,
                        content=message,
                        role=user_role,
                        model_type=model_type
                    )
                    if app_env == 'development':
                        print(f"User message created: {user_message}")

                # Inside ChatPostView.post method
                embedded_context = None
                if allow_embedding and use_embedded_data:
                    similar_docs = await embedding_service.similarity_search(message)
                    if app_env == 'development':
                        print(f"Similar Docs: {similar_docs}")
                    if similar_docs['success'] and similar_docs['data'] and len(similar_docs['data']) > 0:
                        embedded_context = similar_docs['data'][0]['content']
                    else:
                        # Handle empty results gracefully
                        embedded_context = None

                # Get AI response
                ai_response = await chat_service.send_chat(
                    message=message,
                    model_type=model_type,
                    history=history,
                    use_embedded_data=use_embedded_data,
                    embedded_context=embedded_context if 'embedded_context' in locals() else None
                )
                if app_env == 'development':
                    print(f"AI Response: {ai_response}")

                if not ai_response['success']:
                    raise Exception(ai_response['message'])

                if save_chat and chat:
                    # Save AI message if saving is enabled
                    ai_message = await sync_to_async(Message.objects.create)(
                        chat=chat,
                        sender=ai_user,
                        content=ai_response['data']['message'],
                        role=ai_response['data']['role'],
                        model_type=ai_response['data']['model_type']
                    )
                    if app_env == 'development':
                        print(f"AI message created: {ai_message}")

                    # Update chat title if needed
                    # if not history_messages:
                    #     chat.title = f"{chat_title} - {timezone.now().strftime('%Y-%m-%d')}-{timezone.now().strftime('%H:%M:%S')}"
                    #     await sync_to_async(chat.save)()

                    # Return full chat data
                    chat = await sync_to_async(Chat.objects.prefetch_related('messages').get)(id=chat.id)
                    serializer = await sync_to_async(ChatSerializer)(chat)
                    serializer_data = await sync_to_async(getattr)(serializer, 'data')
                    return_data = serializer_data
                else:
                    # Return just the AI response if not saving
                    simulate_real_chat = {
                        'id': chat_id if chat else str(uuid.uuid4()),
                        'creator_id': user.id,
                        'updated_by_id': None,
                        'title': chat_title,
                        'participants': [
                            {
                                'id': user.id,
                                'first_name': user.first_name,
                                'last_name': user.last_name,
                                'username': user.username
                            },
                            {
                                'id': ai_user.id,
                                'first_name': ai_user.first_name,
                                'last_name': ai_user.last_name,
                                'username': ai_user.username
                            }
                        ],
                        # In your simulate_real_chat dictionary, modify the messages list comprehension:
                        'messages': [
                            # Rest of history messages
                            {
                                'id': str(uuid.uuid4()),
                                'content': msg.get('message'),
                                'content_type': 'text/plain',
                                'role': msg.get('role'),
                                'model_type': msg.get('model_type', model_type),
                                'sender': {
                                    'id': user.id if msg.get('role') == 'user' else ai_user.id,
                                    'first_name': user.first_name if msg.get('role') == 'user' else ai_user.first_name,
                                    'last_name': user.last_name if msg.get('role') == 'user' else ai_user.last_name,
                                    'username': user.username if msg.get('role') == 'user' else ai_user.username
                                },
                                'created_at': timezone.now()
                            }
                            for msg in history if msg['role'] != 'system'
                        ] + [
                            msg for msg in [
                                {
                                    'id': str(uuid.uuid4()),
                                    'content': message,
                                    'content_type': 'text/plain',
                                    'role': user_role,
                                    'model_type': model_type,
                                    'sender': {
                                        'id': user.id,
                                        'first_name': user.first_name,
                                        'last_name': user.last_name,
                                        'username': user.username
                                    },
                                    'created_at': timezone.now()
                                },
                                {
                                    'id': str(uuid.uuid4()),
                                    'content': ai_response['data']['message'],
                                    'content_type': ai_response['data'].get('content_type', 'text/plain'),
                                    'role': ai_response['data']['role'],
                                    'model_type': model_type,
                                    'sender': {
                                        'id': ai_user.id,
                                        'first_name': ai_user.first_name,
                                        'last_name': ai_user.last_name,
                                        'username': ai_user.username
                                    },
                                    'created_at': timezone.now()
                                }
                            ] if msg['role'] != 'system'
                        ],
                        'creator': {
                            'id': user.id,
                            'first_name': user.first_name,
                            'last_name': user.last_name,
                            'username': user.username
                        },
                        'updated_by': None,
                        'created_at': timezone.now(),
                        'updated_at': timezone.now()
                    }

                    return_data = simulate_real_chat  # Return the dictionary directly

                return await ApiResponse.async_success(
                    message='Chat processed successfully',
                    data=return_data
                )

            except Exception as e:
                if app_env == 'development':
                    print(f"Error in chat processing: {str(e)}")
                return await ApiResponse.async_error(
                    error=str(e),
                    data=None,
                    http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        else:
            if app_env == 'development':
                print(f"Serializer Errors: {serializer.errors}")
            return await ApiResponse.async_error(
                error='Invalid data provided',
                http_status=status.HTTP_400_BAD_REQUEST,
                data=serializer.errors
            )


class ChatDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, chat_id):
        try:
            ulid_obj = ULID.from_str(chat_id.upper())
            user = request.user
            chat = Chat.objects.get(id=str(ulid_obj), participants=user)
            if not chat:
                return ApiResponse.error(
                    error='Chat Not Found',
                    http_status=status.HTTP_404_NOT_FOUND
                )
            serializer = ChatSerializer(chat)
            return ApiResponse.success(
                data=serializer.data,
                message='Chat Retrieved Successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Chat Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error retrieving chat: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, chat_id):
        try:
            title = request.data.get('title')

            if not title or not title.strip():
                return ApiResponse.error(
                    error='Title cannot be empty',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

            ulid_obj = ULID.from_str(chat_id.upper())
            user = request.user
            chat = Chat.objects.get(id=str(ulid_obj), participants=user)

            chat.title = title.strip()
            chat.updated_by_id = user.id  # Set the updated_by_id
            chat.save()

            serializer = ChatSerializer(chat)
            return ApiResponse.success(
                data=serializer.data,
                message='Chat title updated successfully'
            )

        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Chat Not Found',
                http_status=status.HTTP_404_NOT_FOUND
            )
        except Exception as error:
            return ApiResponse.error(
                error=f'Error updating chat title: {str(error)}',
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, chat_id):
        if request.user.role != 'admin':
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        user = request.user
        try:
            chat = Chat.objects.get(id=chat_id, participants=user)
            chat.delete()
            return ApiResponse.success(
                message='Chat deleted successfully'
            )
        except ObjectDoesNotExist:
            return ApiResponse.error(
                error='Chat not found',
                http_status=status.HTTP_404_NOT_FOUND
            )


class EmbeddingView(AsyncAPIView):
    # authentication_classes = [AsyncJWTAuthentication]
    permission_classes = [IsAuthenticated]

    async def post(self, request):
        data_folder = os.path.join(settings.BASE_DIR, 'data')
        file_names = request.data.get('files', [])
        results = []

        try:
            if allow_embedding:
                await embedding_service.clear_collection()
            if not os.path.exists(data_folder):
                return await ApiResponse.async_error(
                    error='Data folder not found',
                    data=None,
                    http_status=status.HTTP_404_NOT_FOUND
                )

            if file_names:
                files_to_process = [
                    f for f in os.listdir(data_folder)
                    if f in file_names and os.path.isfile(os.path.join(data_folder, f))
                ]
                # print(f"Files to process: {files_to_process}")
                if not files_to_process:
                    return await ApiResponse.async_error(
                        error='No matching files found in data folder',
                        data=None,
                        http_status=status.HTTP_404_NOT_FOUND
                    )
            else:
                files_to_process = [
                    f for f in os.listdir(data_folder)
                    if os.path.isfile(os.path.join(data_folder, f))
                ]
                # print(f"Files to process: {files_to_process}")
                if not files_to_process:
                    return await ApiResponse.async_error(
                        error='No files found in data folder',
                        data=None,
                        http_status=status.HTTP_404_NOT_FOUND
                    )

            for file_name in files_to_process:
                file_path = os.path.join(data_folder, file_name)
                # result = await embedding_service.process_file_path(file_path)
                if allow_embedding:
                    result = await embedding_service.process_file_path_optimize(file_path)
                    print(f"Processing file: {file_name}, Result: {result}")
                    if result['success']:
                        results.append(result['data'])

            return await ApiResponse.async_success(
                message=f'Processed {len(results)} files',
                data=results
            )

        except Exception as e:
            return await ApiResponse.async_error(
                error=str(e),
                data=None
            )

    async def get(self, request):
        """Handle GET request to delete ChromaDB directory"""
        # Start
        # try:
        #     result = await embedding_service.delete_chroma_db()
        #
        #     if result['success']:
        #         return await ApiResponse.async_success(
        #             message=result['message'],
        #             data=result['data']
        #         )
        #     else:
        #         return await ApiResponse.async_error(
        #             error=result['message'],
        #             data=result['data'],
        #             http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
        #         )
        #
        # except Exception as e:
        #     return await ApiResponse.async_error(
        #         error=f'Error handling ChromaDB deletion: {str(e)}',
        #         data=None,
        #         http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
        #     )
        # End

