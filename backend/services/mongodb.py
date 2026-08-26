"""MongoDB service class that interacts with MongoDB for chat information"""

from datetime import datetime, timezone
from uuid import uuid4

from pymongo import MongoClient, errors


class MongoDBService:
    """Service to interact with MongoDB for chat metadata and history."""

    def __init__(self):
        self.username = "mongodb"
        self.password = "YOUR_MONGODB_PASSWORD"
        self.connection_string = f"mongodb+srv://{self.username}:{self.password}@YOUR_CLUSTER.mongodb.net/?retryWrites=true&w=majority&appName=PACEBOT"

        try:
            self.client = MongoClient(self.connection_string)
        except errors.PyMongoError as e:
            print(f"[init] Failed to connect to MongoDB client: {e}")
            self.client = None

    def ping(self):
        """Ping the MongoDB server and check connection."""
        try:
            self.client.admin.command("ping")
            print("connected to MongoDB")
        except errors.PyMongoError as e:
            print(f"[ping] MongoDB ping error: {e}")
            return False
        except Exception as e:
            print(f"[ping] Unexpected error during ping: {e}")
            return False

        try:
            db_names = self.client.list_database_names()
            print(f"Available databases: {db_names}")
            db = self.client["pacebot"]
            chat_metadata_collection = db["chat_metadata"]
            user_doc = chat_metadata_collection.find_one({"user_id": "sample_user"})
        except errors.PyMongoError as e:
            print(f"[ping] Error during DB listing or initial query: {e}")
            return False

        try:
            if not user_doc:
                chat_metadata_collection.insert_one(
                    {
                        "user_id": "sample_user",
                        "chats": [
                            {
                                "id": "sample_chat_id",
                                "title": "Sample Chat",
                                "created_at": datetime.now(timezone.utc),
                                "updated_at": datetime.now(timezone.utc),
                            }
                        ],
                    }
                )
                print("created new sample user with chat metadata")
            else:
                new_chat_id = str(uuid4())
                chat_metadata_collection.update_one(
                    {"user_id": "sample_user"},
                    {
                        "$push": {
                            "chats": {
                                "id": new_chat_id,
                                "title": f"Chat #{new_chat_id[:6]}",
                                "created_at": datetime.now(timezone.utc),
                                "updated_at": datetime.now(timezone.utc),
                            }
                        }
                    },
                )
        except errors.PyMongoError as e:
            print(f"[ping] Error updating/inserting chat metadata: {e}")
            return False

        try:
            user_doc = chat_metadata_collection.find_one({"user_id": "sample_user"})
            print(f"user has {len(user_doc['chats'])} chats")
            print("updated chat_metadata entry in pacebot database")
            return True
        except errors.PyMongoError as e:
            print(f"[ping] Error retrieving updated user_doc: {e}")
            return False

    def wipe_chat_metadata(self):
        """Wipe all chat metadata from the database."""
        try:
            db = self.client["pacebot"]
            chat_metadata_collection = db["chat_metadata"]
        except errors.PyMongoError as e:
            print(f"[wipe_chat_metadata] Error accessing database: {e}")
            return 0

        try:
            result = chat_metadata_collection.delete_many({})
            print(
                f"deleted {result.deleted_count} documents from chat_metadata collection"
            )
            return result.deleted_count
        except errors.PyMongoError as e:
            print(f"[wipe_chat_metadata] Error deleting documents: {e}")
            return 0

    def add_chat_metadata(
        self, user_id, chat_id=None, chat_title=None, user_context=None
    ):
        """Add a new chat metadata entry for a user."""
        try:
            db = self.client["pacebot"]
            chat_metadata_collection = db["chat_metadata"]
        except errors.PyMongoError as e:
            print(f"[add_chat_metadata] Error accessing database: {e}")
            return None

        try:
            if not chat_id:
                chat_id = str(uuid4())
            if not chat_title:
                chat_title = f"Chat #{chat_id[:6]}"
            now = datetime.now(timezone.utc)

            chat_data = {
                "id": chat_id,
                "title": chat_title,
                "created_at": now,
                "updated_at": now,
            }
            if user_context:
                chat_data["user_context"] = user_context

            user_doc = chat_metadata_collection.find_one({"user_id": user_id})

            if not user_doc:
                chat_metadata_collection.insert_one(
                    {"user_id": user_id, "chats": [chat_data]}
                )
                print(f"Created new user {user_id} with chat metadata")
            else:
                chat_metadata_collection.update_one(
                    {"user_id": user_id}, {"$push": {"chats": chat_data}}
                )
                print(f"Added new chat to user {user_id}")
            return chat_id
        except errors.PyMongoError as e:
            print(f"[add_chat_metadata] MongoDB error: {e}")
            return None

    def chat_exists(self, user_id, chat_id):
        """Check if a chat exists for the user."""
        try:
            db = self.client["pacebot"]
            chat_metadata_collection = db["chat_metadata"]
        except errors.PyMongoError as e:
            print(f"[chat_exists] Error accessing database: {e}")
            return False

        try:
            exists = chat_metadata_collection.find_one(
                {"user_id": user_id, "chats.id": chat_id}
            )
            return exists is not None
        except errors.PyMongoError as e:
            print(f"[chat_exists] MongoDB error: {e}")
            return False

    def update_chat_title(self, user_id, chat_id, new_title):
        """Update the title of a specific chat."""
        try:
            db = self.client["pacebot"]
            chat_metadata_collection = db["chat_metadata"]
        except errors.PyMongoError as e:
            print(f"[update_chat_title] Error accessing database: {e}")
            return False

        try:
            now = datetime.now(timezone.utc)
            result = chat_metadata_collection.update_one(
                {"user_id": user_id, "chats.id": chat_id},
                {"$set": {"chats.$.title": new_title, "chats.$.updated_at": now}},
            )

            if result.modified_count > 0:
                print(f"Updated title for chat {chat_id} to '{new_title}'")
                return True
            print(f"No chat found with id {chat_id} for user {user_id}")
            return False
        except errors.PyMongoError as e:
            print(f"[update_chat_title] MongoDB error: {e}")
            return False

    def get_chat_metadata(self, user_id, chat_id):
        """Retrieve metadata for a specific chat."""
        try:
            db = self.client["pacebot"]
            chat_metadata_collection = db["chat_metadata"]
        except errors.PyMongoError as e:
            print(f"[get_chat_metadata] Error accessing database: {e}")
            return None

        try:
            chat_metadata_item = chat_metadata_collection.find_one(
                {"user_id": user_id, "chats.id": chat_id}, {"_id": 0, "chats.$": 1}
            )
            if not chat_metadata_item:
                print(f"Chat metadata with id {chat_id} not found!")
                return None
            print(f"Chat metadata found with id {chat_id}!")
            return chat_metadata_item["chats"][0]
        except errors.PyMongoError as e:
            print(f"[get_chat_metadata] MongoDB error: {e}")
            return None

    def update_chat_user_context(self, user_id, chat_id, user_context):
        """Update the user context of a specific chat."""
        try:
            db = self.client["pacebot"]
            chat_metadata_collection = db["chat_metadata"]
        except errors.PyMongoError as e:
            print(f"[update_chat_user_context] Error accessing database: {e}")
            return False

        try:
            now = datetime.now(timezone.utc)
            result = chat_metadata_collection.update_one(
                {"user_id": user_id, "chats.id": chat_id},
                {
                    "$set": {
                        "chats.$.user_context": user_context,
                        "chats.$.updated_at": now,
                    }
                },
            )

            if result.modified_count > 0:
                updated_metadata = chat_metadata_collection.find_one(
                    {"user_id": user_id, "chats.id": chat_id}
                )
                for chat in updated_metadata.get("chats", []):
                    if chat.get("id") == chat_id:
                        return chat
                return None
            print(f"No chat found with id {chat_id} for user {user_id}")
            return False
        except errors.PyMongoError as e:
            print(f"[update_chat_user_context] MongoDB error: {e}")
            return False

    def add_message_to_chat(self, user_id, chat_id, message, is_user):
        """Add a message to a specific chat."""
        try:
            db = self.client["pacebot"]
            chat_history_collection = db["chat_history"]
        except errors.PyMongoError as e:
            print(f"[add_message_to_chat] Error accessing database: {e}")
            return None

        try:
            chat_history_item = chat_history_collection.find_one(
                {"user_id": user_id, "id": chat_id}
            )
            role = "user" if is_user else "assistant"
            message_item = {
                "role": role,
                "content": message,
            }

            if not chat_history_item:
                chat_history_collection.insert_one(
                    {
                        "id": chat_id,
                        "user_id": user_id,
                        "time_created": datetime.utcnow().isoformat(),
                        "messages": [message_item],
                    }
                )
                print(f"Created new chat {chat_id}")
            else:
                chat_history_collection.update_one(
                    {"user_id": user_id, "id": chat_id},
                    {"$push": {"messages": message_item}},
                )
                print(f"Added message to chat {chat_id}")

            return chat_id
        except errors.PyMongoError as e:
            print(f"[add_message_to_chat] MongoDB error: {e}")
            return None

    def get_chat_history(self, user_id, chat_id):
        """gets entire chat history for specific chat for user"""
        try:
            db = self.client["pacebot"]
            chat_history_collection = db["chat_history"]
        except errors.PyMongoError as e:
            print(f"[get_chat_history] Error accessing database: {e}")
            return None

        try:
            chat_history_item = chat_history_collection.find_one(
                {"user_id": user_id, "id": chat_id}
            )
            if not chat_history_item:
                print(f"Chat history with chat_id: {chat_id} not found!")
                return None
            print(f"Chat history found with chat_id: {chat_id}")
            return chat_history_item["messages"]
        except errors.PyMongoError as e:
            print(f"[get_chat_history] MongoDB error: {e}")
            return None

    def get_user_chats(self, user_id):
        """Gets all user chat metadata information"""
        try:
            db = self.client["pacebot"]
            chat_metadata_collection = db["chat_metadata"]
        except errors.PyMongoError as e:
            print(f"[get_user_chats] Error accessing database: {e}")
            return {"metadatas": []}

        try:
            user_exists = (
                chat_metadata_collection.count_documents({"user_id": user_id}) > 0
            )
            if not user_exists:
                print(f"User {user_id} not found")
                return {"metadatas": []}

            pipeline = [
                {"$match": {"user_id": user_id}},
                {"$unwind": "$chats"},
                {"$project": {"_id": 0, "id": "$chats.id", "title": "$chats.title"}},
            ]
            chats = list(chat_metadata_collection.aggregate(pipeline))
            print(f"Found {len(chats)} chats for user {user_id}")
            return {"metadatas": chats}
        except errors.PyMongoError as e:
            print(f"[get_user_chats] MongoDB error: {e}")
            return {"metadatas": []}

    def delete_all_chats(self, user_id):
        """Deletes all chats with given user_id"""
        try:
            db = self.client["pacebot"]
            db["chat_metadata"].delete_one({"user_id": user_id})
            db["chat_history"].delete_many({"user_id": user_id})
            return True
        except errors.PyMongoError as e:
            print(f"[delete_all_chats] MongoDB error: {e}")
            return False

    def delete_chat(self, user_id, chat_id):
        """Deletes specific chat for given user_id and chat_id"""
        try:
            db = self.client["pacebot"]
            db["chat_metadata"].update_one(
                {"user_id": user_id}, {"$pull": {"chats": {"id": chat_id}}}
            )
            db["chat_history"].delete_one({"user_id": user_id, "id": chat_id})
            return True
        except errors.PyMongoError as e:
            print(f"[delete_chat] MongoDB error: {e}")
            return False
