from datetime import datetime
from typing import Optional

# Required for MongoDB operations
from pymongo import MongoClient
from pymongo.collection import Collection
from bson.objectid import ObjectId
#from pymongo.errors import ConnectionError, InvalidId

# --- Configuration Constants ---
# Use 127.0.0.1 instead of localhost for better cross-platform compatibility
MONGO_URI = "mongodb://127.0.0.1:27017/"
DATABASE_NAME = "ProjectDB"
COLLECTION_NAME = "tasks"

# Task Structure Type Hint
Task = dict[str, any]

# Initialize global client and collection reference
CLIENT: Optional[MongoClient] = None
TASKS_COLLECTION: Optional[Collection[Task]] = None


def init_mongodb():
    """Establishes connection to MongoDB and initializes the collection."""
    global CLIENT, TASKS_COLLECTION

    print(f"Attempting to connect to MongoDB at {MONGO_URI}...")
    try:
        # Connect to MongoDB
        CLIENT = MongoClient(MONGO_URI)
        # The ismaster command is cheap and does not require auth.
        CLIENT.admin.command('ismaster')

        db = CLIENT[DATABASE_NAME]
        TASKS_COLLECTION = db[COLLECTION_NAME]
        print("✅ Successfully connected and initialized MongoDB services!")
        return True
    except ConnectionError as e:
        print(f"❌ Error connecting to MongoDB. Please ensure MongoDB is running at {MONGO_URI}.")
        print(f"Details: {e}")
        return False
    except Exception as e:
        print(f"❌ An unexpected error occurred during connection: {e}")
        return False


def create_task(title: str, description: str, due_date_str: str) -> Optional[ObjectId]:
    """
    Creates a new task document in the collection.

    :param title: The title of the task.
    :param description: A brief description.
    :param due_date_str: The due date in string format (e.g., 'YYYY-MM-DD').
    :return: The ID of the inserted document, or None on failure.
    """
    if TASKS_COLLECTION is None:
        print("Database connection not established.")
        return None

    # Data is stored as a Python dictionary (a JSON document)
    task_document: Task = {
        "title": title,
        "description": description,
        "due_date": due_date_str,  # Storing as string for simple sorting/filtering
        "is_completed": False,
        "created_at": datetime.now()
    }

    # Use insert_one() method
    result = TASKS_COLLECTION.insert_one(task_document)
    print(f"\n[CREATE] Task created with ID: {result.inserted_id}")
    return result.inserted_id


def read_tasks(completed_only: bool = False) -> None:
    """
    Reads and prints a list of tasks, optionally filtering by completion status.

    :param completed_only: If True, only show completed tasks.
    """
    if TASKS_COLLECTION is None:
        print("Database connection not established.")
        return

    query: dict = {"is_completed": completed_only} if completed_only else {}

    # Use find() method to get all documents matching the query, sorted by due date
    # sort("due_date", 1) means ascending order (1 is ascending, -1 is descending)
    task_cursor = TASKS_COLLECTION.find(query).sort("due_date", 1)

    print("\n--- Current Tasks ---")

    tasks = list(task_cursor)
    if not tasks:
        print(f"No {'completed ' if completed_only else ''}tasks found.")
        return

    for task in tasks:
        status = "✅ COMPLETE" if task['is_completed'] else "⏳ PENDING "

        # We need to explicitly import ObjectId to convert the _id field if querying manually
        # but pymongo handles the BSON ObjectId during retrieval.
        task_id = str(task['_id'])

        print(f"ID: {task_id} | Status: {status} | Due: {task.get('due_date', 'N/A')} | Title: {task['title']}")
        print(f"  Description: {task['description'][:70]}...")


def update_task_status(task_id_str: str, new_status: bool = True) -> bool:
    """
    Updates the completion status of a single task by its ID.

    :param task_id_str: The string representation of the MongoDB ObjectId.
    :param new_status: The new completion status (True for complete, False for pending).
    :return: True if update was successful, False otherwise.
    """
    if TASKS_COLLECTION is None:
        print("Database connection not established.")
        return False

    try:
        # 1. Define the filter (which document to update)
        # ObjectId() must be used to query against the primary key (_id)
        filter_query: dict = {"_id": ObjectId(task_id_str)}

        # 2. Define the update operation using the $set operator
        update_operation: dict = {
            "$set": {
                "is_completed": new_status,
                "updated_at": datetime.now()
            }
        }

        # Use update_one() method
        result = TASKS_COLLECTION.update_one(filter_query, update_operation)

        if result.matched_count > 0 and result.modified_count > 0:
            print(f"\n[UPDATE] Task ID {task_id_str} status updated to {'COMPLETE' if new_status else 'PENDING'}.")
            return True
        elif result.matched_count > 0 and result.modified_count == 0:
            print(
                f"\n[UPDATE] Task ID {task_id_str} status was already {'COMPLETE' if new_status else 'PENDING'} (No change needed).")
            return True
        else:
            print(f"\n[ERROR] Update failed: No task found with ID {task_id_str}.")
            return False

    #except InvalidId:
      #  print(f"\n[ERROR] Invalid Task ID format: '{task_id_str}'. Please provide a valid 24-character hex string.")
       # return False
    except Exception as e:
        print(f"\n[ERROR] An unexpected error occurred during update: {e}")
        return False


def delete_task(task_id_str: str) -> bool:
    """
    Deletes a single task by its ID.

    :param task_id_str: The string representation of the MongoDB ObjectId.
    :return: True if deletion was successful, False otherwise.
    """
    if TASKS_COLLECTION is None:
        print("Database connection not established.")
        return False

    try:
        # Define the filter
        filter_query: dict = {"_id": ObjectId(task_id_str)}

        # Use delete_one() method
        result = TASKS_COLLECTION.delete_one(filter_query)

        if result.deleted_count > 0:
            print(f"\n[DELETE] Task ID {task_id_str} deleted successfully.")
            return True
        else:
            print(f"\n[ERROR] Deletion failed: No task found with ID {task_id_str}.")
            return False

    #except InvalidId:
     #   print(f"\n[ERROR] Invalid Task ID format: '{task_id_str}'. Please provide a valid 24-character hex string.")
      #  return False
    except Exception as e:
        print(f"\n[ERROR] An unexpected error occurred during deletion: {e}")
        return False


def main():
    """Main execution function to demonstrate CRUD operations."""
    if not init_mongodb():
        return

    # --- 1. CREATE Operations ---
    task1_id = create_task("Finish Mongo CRUD Project", "Build all four functions and format the code.", "2025-12-01")
    task2_id = create_task("Review Python Math", "Refresher on linear algebra and statistics basics.", "2025-11-25")

    # --- 2. READ Operation (Initial list) ---
    print("\n\n--- 2. Initial List of All Tasks ---")
    read_tasks()

    # --- 3. UPDATE Operation ---
    # We use the ID returned from the first creation step
    if task1_id:
        task1_id_str = str(task1_id)
        print(f"\n\n--- 3. Updating Task ID: {task1_id_str} to COMPLETE ---")
        update_task_status(task1_id_str, new_status=True)

        # 4. READ Operation again to verify update
        print("\n\n--- 4. List After Update (Task 1 should be complete) ---")
        read_tasks()

        print("\n\n--- 4b. List of ONLY Completed Tasks ---")
        read_tasks(completed_only=True)

        # 5. DELETE Operation
        print(f"\n\n--- 5. Deleting Task ID: {task1_id_str} ---")
        delete_task(task1_id_str)

    else:
        print("\nSkipping update and delete demonstration because task creation failed.")

    # --- 6. Final Read to see if the task is gone ---
    print("\n\n--- 6. Final List (Task 1 should be deleted) ---")
    read_tasks()

    # --- Close Connection ---
    if CLIENT:
        CLIENT.close()
        print("\nConnection closed.")


if __name__ == "__main__":
    main()