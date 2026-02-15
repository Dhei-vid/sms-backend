from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .models import Chat, Message
from .serializers import ChatSerializer, ChatRequestSerializer
from .services.embedding_service import EmbeddingService
from .services.chat_service import ChatService
import os
from django.conf import settings
from django.utils import timezone
from asgiref.sync import sync_to_async
from api.helpers import ApiResponse
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Count, Q
from rest_framework.generics import ListCreateAPIView
from api.pagination import CustomPagination
from ulid import ULID
from adrf.views import APIView as AsyncAPIView
from users.models import CustomUser
import uuid
from schools.models import School
from stakeholders.models import Stakeholder

allow_embedding = settings.ALLOW_EMBEDDING
app_env = settings.APP_ENVIRONMENT


def _add_school_chat_participants(chat, chat_type, school_id):
    """Add participants to a general or staff chat. Sync only.
    - general: everyone (parent, student, teacher, staff) with a user account.
    - staff (academic): teachers only.
    """
    if not school_id or chat_type not in ('general', 'staff'):
        return
    if chat_type == 'general':
        # General = all roles see it: parent, student, teacher, staff (with user linked)
        qs = Stakeholder.objects.filter(
            school_id=school_id,
            type__in=['staff', 'teacher', 'parent', 'student'],
            user__isnull=False,
        )
    else:
        # Academic (staff) = teachers only
        qs = Stakeholder.objects.filter(school_id=school_id, type='teacher', user__isnull=False)
    user_ids = [uid for uid in qs.values_list('user_id', flat=True).distinct() if uid]
    if user_ids:
        chat.participants.add(*user_ids)


def _find_or_create_1to1_chat(sender_user, recipient_id, chat_title):
    """
    Find existing 1:1 chat between sender and recipient, or create one.
    recipient_id is the recipient's user id (ULID string).
    Returns (chat, error_message). error_message is None on success.
    """
    if not recipient_id:
        return None, "Recipient not found"
    recipient_id_str = str(recipient_id).strip().lower()
    recipient = CustomUser.objects.filter(id=recipient_id_str).first()
    if not recipient:
        return None, "Recipient not found"
    if recipient.id == sender_user.id:
        return None, "Cannot message yourself"
    # 1:1 chat: exactly two participants, type is null
    one_to_one = (
        Chat.objects.filter(participants=sender_user)
        .filter(participants=recipient)
        .filter(type__isnull=True)
        .annotate(pcount=Count("participants"))
        .filter(pcount=2)
        .order_by("created_at")
        .first()
    )
    if one_to_one:
        return one_to_one, None
    chat = Chat.objects.create(
        title=chat_title or f"Chat - {sender_user.id} & {recipient.id}",
        creator_id=sender_user.id,
        type=None,
    )
    chat.participants.add(sender_user, recipient)
    return chat, None


if allow_embedding:
    embedding_service = EmbeddingService()
chat_service = ChatService()


class ChatView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChatSerializer
    pagination_class = CustomPagination

    def get_queryset(self):
        user = self.request.user
        q = Q(participants=user)
        # Also include general/staff chats for user's school (so students see General Conversation)
        if user.school_id and user.role in ['student', 'teacher', 'parent', 'staff']:
            school_q = Q(school_id=user.school_id, is_deleted=False)
            if user.role in ['student', 'parent']:
                school_q &= Q(type='general')
            else:
                school_q &= Q(type__in=['general', 'staff'])
            q = q | school_q
        return Chat.objects.filter(q).distinct().order_by('-updated_at')

    def list(self, request, *args, **kwargs):
        try:
            queryset = self.get_queryset().filter(is_deleted=False)
            if request.user.role == 'admin':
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
            recipient_id = data.get('recipient_id')
            school_id = data.get('school_id', request.user.school_id)
            chat_title = data.get('title')
            model_type = data.get('model_type')
            use_embedded_data = data.get('use_embedded_data')
            message = data['message']
            save_chat = data.get('save_chat', False)
            request_history = data.get('history', [])
            user_role = 'user'
            ai_user = None
            chat_type = data.get('type', None)
            now = timezone.now()
            timezone_string = f"{now.strftime('%Y-%m-%d')}-{now.strftime('%H:%M:%S')}"
            ai_response = {}
            found_school = None

            try:
                if school_id and chat_type and chat_type != 'ai':
                    # Run the ORM query safely in a separate thread
                    found_school = await sync_to_async(
                        lambda: School.objects.filter(id=school_id).first()
                    )()

                    if not found_school:
                        return await ApiResponse.async_error(
                            error='School Not Found',
                            http_status=status.HTTP_404_NOT_FOUND
                        )

                if not chat_title:
                    if chat_type == 'general':
                        chat_title = f'General Chat - {timezone_string}'
                    elif chat_type == 'staff':
                        chat_title = f'Staff Chat - {timezone_string}'
                    elif not chat_type or chat_type != 'ai':
                        chat_title = f'Chat - {timezone_string}'

                    if chat_type == 'ai':
                        # Get AI Title response
                        ai_title_response = await chat_service.generate_chat_title(
                            message=message,
                            model_type=chat_service.llama_3_1_8_b_instant
                        )
                        if app_env == 'development':
                            print(f"AI Title Response: {ai_title_response}")

                        if not ai_title_response['success']:
                            raise Exception(ai_title_response['message'])
                        if app_env == 'development':
                            print(f"Chat Title Response: {ai_title_response}")
                        response_title = ai_title_response['data']['message']
                        if app_env == 'development':
                            print(f"Chat Response Title: {response_title}")
                        chat_title =  f"{response_title.strip('"\\')} - {timezone_string}"
                        if app_env == 'development':
                            print(f"Chat Title: {chat_title}")

                # Handle chat and history based on save_chat flag
                if save_chat:
                    # Create or retrieve chat
                    if chat_id:
                        chat_id_lower = str(chat_id).lower()
                        if chat_type == 'ai':
                            chat = await sync_to_async(Chat.objects.get)(id=chat_id_lower, participants=user)
                        elif chat_type is not None:
                            chat = await sync_to_async(Chat.objects.get)(id=chat_id_lower, type=chat_type)
                            is_user_participant = await sync_to_async(chat.participants.filter(id=request.user.id).exists)()
                            if not is_user_participant:
                                if app_env == 'development':
                                    print(f"Adding User {request.user.username} to chat participants")
                                await sync_to_async(chat.participants.add)(request.user)
                            if chat_type in ('general', 'staff') and getattr(chat, 'school_id', None):
                                await sync_to_async(_add_school_chat_participants)(chat, chat_type, chat.school_id)
                        else:
                            # 1:1 chat: get by id, type is null
                            chat = await sync_to_async(Chat.objects.get)(id=chat_id_lower, type__isnull=True)
                            is_user_participant = await sync_to_async(chat.participants.filter(id=request.user.id).exists)()
                            if not is_user_participant:
                                if app_env == 'development':
                                    print(f"Adding User {request.user.username} to chat participants")
                                await sync_to_async(chat.participants.add)(request.user)

                        if app_env == 'development':
                            print(f"Chat ID Found: {chat}")
                    else:
                        if chat_type == 'ai':
                            chat = await sync_to_async(Chat.objects.create)(title=chat_title, creator_id=user.id)
                        elif chat_type in ('general', 'staff'):
                            found_chat = await sync_to_async(lambda: Chat.objects.filter(school_id=found_school.id if found_school else None, type=chat_type).order_by("created_at").first())()
                            if found_chat:
                                chat = found_chat
                            else:
                                chat = await sync_to_async(Chat.objects.create)(title=chat_title, creator_id=user.id, school_id=found_school.id if found_school else None, type=chat_type)
                            is_user_participant = await sync_to_async(
                                chat.participants.filter(id=request.user.id).exists)()
                            if not is_user_participant:
                                if app_env == 'development':
                                    print(f"Adding User {request.user.username} to chat participants")
                                await sync_to_async(chat.participants.add)(request.user)
                            if chat_type in ('general', 'staff') and found_school:
                                await sync_to_async(_add_school_chat_participants)(chat, chat_type, found_school.id)
                        elif recipient_id is not None:
                            # 1:1: find or create chat between current user and recipient
                            chat, err = await sync_to_async(_find_or_create_1to1_chat)(
                                request.user, recipient_id, chat_title or f"Chat - {timezone_string}"
                            )
                            if err:
                                return await ApiResponse.async_error(
                                    error=err,
                                    http_status=status.HTTP_400_BAD_REQUEST,
                                )
                        else:
                            # Legacy: create generic chat when no type and no recipient
                            found_chat = await sync_to_async(lambda: Chat.objects.filter(school_id=found_school.id if found_school else None, type=chat_type).order_by("created_at").first())()
                            if chat_type in ['general', 'staff'] and found_chat:
                                chat = found_chat
                            else:
                                chat = await sync_to_async(Chat.objects.create)(title=chat_title, creator_id=user.id, school_id=found_school.id if found_school else None, type=chat_type)
                            is_user_participant = await sync_to_async(
                                chat.participants.filter(id=request.user.id).exists)()
                            if not is_user_participant:
                                if app_env == 'development':
                                    print(f"Adding User {request.user.username} to chat participants")
                                await sync_to_async(chat.participants.add)(request.user)
                            if chat_type in ('general', 'staff') and found_school:
                                await sync_to_async(_add_school_chat_participants)(chat, chat_type, found_school.id)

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

                if chat_type == 'ai':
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
                    if chat_type == 'ai':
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
                if chat_type == 'ai' and allow_embedding and use_embedded_data:
                    similar_docs = await embedding_service.similarity_search(message)
                    if app_env == 'development':
                        print(f"Similar Docs: {similar_docs}")
                    if similar_docs['success'] and similar_docs['data'] and len(similar_docs['data']) > 0:
                        embedded_context = similar_docs['data'][0]['content']
                    else:
                        # Handle empty results gracefully
                        embedded_context = None

                if chat_type == 'ai':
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
                    if chat_type == 'ai':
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

                    # Return full chat data
                    chat = await sync_to_async(Chat.objects.prefetch_related('messages').get)(id=chat.id)
                    serializer = await sync_to_async(ChatSerializer)(chat)
                    serializer_data = await sync_to_async(getattr)(serializer, 'data')
                    return_data = serializer_data
                else:
                    if chat_type == 'ai':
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
                                } if ai_user else None
                            ],
                            'messages': [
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
                        return_data = simulate_real_chat
                    else:
                        return await ApiResponse.async_error(
                            error='save_chat is required for non-AI chats',
                            http_status=status.HTTP_400_BAD_REQUEST
                        )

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
            chat_id_str = str(ulid_obj).lower()
            user = request.user
            try:
                chat = Chat.objects.get(id=chat_id_str, participants=user)
            except ObjectDoesNotExist:
                chat = None
            if chat is None:
                chat = Chat.objects.filter(
                    id=chat_id_str,
                    type__in=['general', 'staff'],
                ).first()
                if not chat:
                    return ApiResponse.error(
                        error='Chat Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                if chat.school_id is not None and chat.school_id != user.school_id:
                    return ApiResponse.error(
                        error='Chat Not Found',
                        http_status=status.HTTP_404_NOT_FOUND
                    )
                chat.participants.add(user)
            if chat.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Chat already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )
            message_limit = min(
                int(request.query_params.get('message_limit', 20)),
                100
            )
            message_before = request.query_params.get('message_before')
            messages_qs = Message.objects.filter(chat=chat).order_by('-created_at')
            if message_before:
                try:
                    before_msg = Message.objects.get(
                        id=str(message_before).lower(), chat=chat
                    )
                    messages_qs = messages_qs.filter(created_at__lt=before_msg.created_at)
                except (ObjectDoesNotExist, ValueError):
                    pass
            messages_page = list(messages_qs[: message_limit + 1])
            has_more_messages = len(messages_page) > message_limit
            if has_more_messages:
                messages_page = messages_page[:message_limit]
            messages_asc = sorted(messages_page, key=lambda m: m.created_at)
            chat_data = ChatSerializer(
                chat,
                context={'messages': messages_asc}
            ).data
            chat_data['has_more_messages'] = has_more_messages
            return ApiResponse.success(
                data=chat_data,
                message='Chat Retrieved Successfully'
            )
        except (ValueError, TypeError):
            return ApiResponse.error(
                error='Chat Not Found',
                http_status=status.HTTP_404_NOT_FOUND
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
            chat_id_str = str(ulid_obj).lower()
            user = request.user
            chat = Chat.objects.get(id=chat_id_str, participants=user)

            if chat.is_deleted and request.user.role != 'admin':
                return ApiResponse.error(
                    error='Chat already deleted',
                    http_status=status.HTTP_400_BAD_REQUEST
                )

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
        if request.user.role not in ['admin', 'moderator']:
            return ApiResponse.error(
                error='You do not have permission to delete this resource',
                http_status=status.HTTP_403_FORBIDDEN
            )
        user = request.user
        try:
            chat_id_str = str(ULID.from_str(chat_id.upper())).lower()
            chat = Chat.objects.get(id=chat_id_str, participants=user)
            if request.user.role == 'admin':
                chat.delete()
            else:
                if chat.is_deleted:
                    return ApiResponse.error(
                        error='Chat already deleted',
                        http_status=status.HTTP_400_BAD_REQUEST
                    )
                chat.soft_delete()
            return ApiResponse.success(
                message='Chat deleted successfully'
            )
        except (ValueError, TypeError):
            return ApiResponse.error(
                error='Chat not found',
                http_status=status.HTTP_404_NOT_FOUND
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

