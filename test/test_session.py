import pytest
from fastapi.testclient import TestClient
from main import app
from router.session import session_store, chat_store

client = TestClient(app)

@pytest.fixture(autouse=True)
def clear_stores():
    """Clear the session and chat stores before each test"""
    session_store.clear()
    chat_store.clear()
    yield

def test_create_session():
    """Test creating a new session"""
    response = client.post("/sessions/", json={"session_user": "test_user"})
    
    assert response.status_code == 201
    data = response.json()
    assert data["session_id"] == 1
    assert data["session_user"] == "test_user"
    assert "created_at" in data
    
    # Verify session store is updated
    assert len(session_store) == 1
    assert session_store[0].session_user == "test_user"
    
    # Verify chat store is initialized
    assert 1 in chat_store
    assert chat_store[1] == []

def test_create_multiple_sessions():
    """Test creating multiple sessions with incremented IDs"""
    # Create first session
    response1 = client.post("/sessions/", json={"session_user": "user1"})
    assert response1.status_code == 201
    assert response1.json()["session_id"] == 1
    
    # Create second session
    response2 = client.post("/sessions/", json={"session_user": "user2"})
    assert response2.status_code == 201
    assert response2.json()["session_id"] == 2
    
    # Verify both sessions exist in store
    assert len(session_store) == 2
    assert session_store[0].session_user == "user1"
    assert session_store[1].session_user == "user2"

def test_create_session_invalid_user():
    """Test creating a session with an empty user name"""
    response = client.post("/sessions/", json={"session_user": ""})
    
    assert response.status_code == 422  # Validation error

def test_add_message_to_session():
    """Test adding a message to an existing session"""
    # Create a session first
    create_response = client.post("/sessions/", json={"session_user": "test_user"})
    session_id = create_response.json()["session_id"]
    
    # Add a message
    message_response = client.post(
        f"/sessions/{session_id}/message", 
        json={"role": "user", "content": "Hello world"}
    )
    
    assert message_response.status_code == 201
    assert message_response.json() == {"message": "Message added successfully"}
    
    # Verify message was added to chat store
    assert len(chat_store[session_id]) == 1
    assert chat_store[session_id][0].role == "user"
    assert chat_store[session_id][0].content == "Hello world"

def test_add_message_to_nonexistent_session():
    """Test adding a message to a session that doesn't exist"""
    response = client.post(
        "/sessions/999/message", 
        json={"role": "user", "content": "Hello world"}
    )
    
    assert response.status_code == 404
    assert response.json()["detail"] == "Session not found"

def test_add_message_with_invalid_role():
    """Test adding a message with an invalid role"""
    # Create a session first
    create_response = client.post("/sessions/", json={"session_user": "test_user"})
    session_id = create_response.json()["session_id"]
    
    # Try to add a message with invalid role
    response = client.post(
        f"/sessions/{session_id}/message", 
        json={"role": "invalid_role", "content": "Hello world"}
    )
    
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid role. Must be 'user' or 'assistant'."

def test_add_message_with_empty_content():
    """Test adding a message with empty content"""
    # Create a session first
    create_response = client.post("/sessions/", json={"session_user": "test_user"})
    session_id = create_response.json()["session_id"]
    
    # Try to add a message with empty content
    response = client.post(
        f"/sessions/{session_id}/message", 
        json={"role": "user", "content": ""}
    )
    
    assert response.status_code == 422  # Validation error

def test_get_messages_from_session():
    """Test getting all messages from a session"""
    # Create a session
    create_response = client.post("/sessions/", json={"session_user": "test_user"})
    session_id = create_response.json()["session_id"]
    
    # Add two messages
    client.post(
        f"/sessions/{session_id}/message", 
        json={"role": "user", "content": "Hello"}
    )
    client.post(
        f"/sessions/{session_id}/message", 
        json={"role": "assistant", "content": "Hi there"}
    )
    
    # Get messages
    response = client.get(f"/sessions/{session_id}/messages")
    
    assert response.status_code == 200
    messages = response.json()
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "Hi there"

def test_get_messages_from_nonexistent_session():
    """Test getting messages from a session that doesn't exist"""
    response = client.get("/sessions/999/messages")
    
    assert response.status_code == 404
    assert response.json()["detail"] == "Session not found"

def test_get_messages_with_role_filter():
    """Test getting messages filtered by role"""
    # Create a session
    create_response = client.post("/sessions/", json={"session_user": "test_user"})
    session_id = create_response.json()["session_id"]
    
    # Add messages with different roles
    client.post(
        f"/sessions/{session_id}/message", 
        json={"role": "user", "content": "Hello"}
    )
    client.post(
        f"/sessions/{session_id}/message", 
        json={"role": "assistant", "content": "Hi there"}
    )
    client.post(
        f"/sessions/{session_id}/message", 
        json={"role": "user", "content": "How are you?"}
    )
    
    # Get user messages only
    user_response = client.get(f"/sessions/{session_id}/messages?role=user")
    
    assert user_response.status_code == 200
    user_messages = user_response.json()
    assert len(user_messages) == 2
    assert all(msg["role"] == "user" for msg in user_messages)
    
    # Get assistant messages only
    assistant_response = client.get(f"/sessions/{session_id}/messages?role=assistant")
    
    assert assistant_response.status_code == 200
    assistant_messages = assistant_response.json()
    assert len(assistant_messages) == 1
    assert all(msg["role"] == "assistant" for msg in assistant_messages)
    
    # Get messages with non-existent role
    empty_response = client.get(f"/sessions/{session_id}/messages?role=non_existent")
    
    assert empty_response.status_code == 200
    assert len(empty_response.json()) == 0
