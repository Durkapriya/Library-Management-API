
from flask import Flask, request, jsonify
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

app = Flask(__name__)

# MongoDB connection
MONGO_URI = os.getenv("MONGO_URI")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)

db = client["LibraryDB"]
books_collection = db["books"]


# Convert MongoDB data into JSON
def serialize_book(book):
    book["_id"] = str(book["_id"])
    return book


# Test API and MongoDB connection
@app.route("/", methods=["GET"])
def home():
    try:
        client.admin.command("ping")
        return jsonify({
            "message": "Library Management API is running!",
            "database": "Connected"
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 1. Add a book
@app.route("/books", methods=["POST"])
def add_book():
    data = request.get_json()

    if not data:
        return jsonify({"error": "JSON data required"}), 400

    required_fields = ["title", "author", "category", "price", "available"]

    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"{field} is required"}), 400

    if not all(isinstance(data[field], str) and data[field].strip()
               for field in ["title", "author", "category"]):
        return jsonify({"error": "Title, author and category must be non-empty strings"}), 400

    if isinstance(data["price"], bool) or not isinstance(data["price"], (int, float)) or data["price"] < 0:
        return jsonify({"error": "Price must be a non-negative number"}), 400

    if not isinstance(data["available"], bool):
        return jsonify({"error": "Available must be true or false"}), 400

    book = {
        "title": data["title"].strip(),
        "author": data["author"].strip(),
        "category": data["category"].strip(),
        "price": data["price"],
        "available": data["available"]
    }

    result = books_collection.insert_one(book)
    book["_id"] = str(result.inserted_id)

    return jsonify({
        "message": "Book added successfully",
        "book": book
    }), 201


# 2. Display all books
@app.route("/books", methods=["GET"])
def get_books():
    books = list(books_collection.find())

    return jsonify({
        "message": "All books",
        "books": [serialize_book(book) for book in books]
    }), 200


# 3. Search books by title
@app.route("/books/search", methods=["GET"])
def search_book():
    title = request.args.get("title", "").strip()

    if not title:
        return jsonify({"error": "Please provide a book title"}), 400

    books = list(books_collection.find({
        "title": {"$regex": title, "$options": "i"}
    }))

    return jsonify({
        "message": "Search results",
        "books": [serialize_book(book) for book in books]
    }), 200


# 4. Update book details
@app.route("/books/<book_id>", methods=["PUT"])
def update_book(book_id):
    if not ObjectId.is_valid(book_id):
        return jsonify({"error": "Invalid book ID"}), 400

    data = request.get_json()

    if not data:
        return jsonify({"error": "JSON data required"}), 400

    allowed_fields = ["title", "author", "category", "price", "available"]
    update_data = {
        key: value for key, value in data.items()
        if key in allowed_fields
    }

    if not update_data:
        return jsonify({"error": "No valid fields to update"}), 400

    for field in ["title", "author", "category"]:
        if field in update_data:
            if not isinstance(update_data[field], str) or not update_data[field].strip():
                return jsonify({"error": f"{field} must be a non-empty string"}), 400
            update_data[field] = update_data[field].strip()

    if "price" in update_data:
        price = update_data["price"]
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price < 0:
            return jsonify({"error": "Price must be a non-negative number"}), 400

    if "available" in update_data:
        if not isinstance(update_data["available"], bool):
            return jsonify({"error": "Available must be true or false"}), 400

    result = books_collection.update_one(
        {"_id": ObjectId(book_id)},
        {"$set": update_data}
    )

    if result.matched_count == 0:
        return jsonify({"error": "Book not found"}), 404

    updated_book = books_collection.find_one({"_id": ObjectId(book_id)})

    return jsonify({
        "message": "Book updated successfully",
        "book": serialize_book(updated_book)
    }), 200


# 5. Delete a book
@app.route("/books/<book_id>", methods=["DELETE"])
def delete_book(book_id):
    if not ObjectId.is_valid(book_id):
        return jsonify({"error": "Invalid book ID"}), 400

    result = books_collection.delete_one({
        "_id": ObjectId(book_id)
    })

    if result.deleted_count == 0:
        return jsonify({"error": "Book not found"}), 404

    return jsonify({
        "message": "Book deleted successfully"
    }), 200


# 6. Display available books only
@app.route("/books/available", methods=["GET"])
def available_books():
    books = list(books_collection.find({
        "available": True
    }))

    return jsonify({
        "message": "Available books",
        "books": [serialize_book(book) for book in books]
    }), 200


if __name__ == "__main__":
    app.run(debug=True)
