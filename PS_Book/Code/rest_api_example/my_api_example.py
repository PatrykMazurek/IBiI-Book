from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

class Move(BaseModel):
    title: str
    author: str
    description: str
    year_published: int
    move_type: str
    watched: int

moves = {
    1: {
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "description": "",
        "year_published": 2008,
        "move_type" : "sci-fi",
        "watched" : 0
    },
    2: {
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "description": "",
        "year_published": 2008,
        "move_type" : "sci-fi",
        "watched" : 0
    }
}

@app.get("/")
def home():
    return {"message": "API do zarządzania własną biblioteką filmów "}

@app.get("/moves")
def get_moves():
    return moves

@app.get("/moves/{move_id}")
def get_move(move_id: int):
    if move_id not in moves:
        raise HTTPException(status_code=404, detail="Film nie została znaleziony")
    return moves[move_id]

@app.post("/moves", status_code=201)
def create_move(move: Move):
    new_id = max(moves.keys()) + 1 if moves else 1
    moves[new_id] = {
        "title": move.title,
        "author": move.author,
        "year": move.year
    }
    return {
        "id": new_id,
        "move": moves[new_id]
    }

@app.delete("/moves/{move_id}")
def delete_move(move_id: int):
    if move_id not in moves:
        raise HTTPException(status_code=404, detail="Film nie została znaleziony")
    deleted_move = moves.pop(move_id)
    return {
        "message": "Film został usunięty",
        "move": deleted_move
    }