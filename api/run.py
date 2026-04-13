import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "main:app",        # "filename:variable_name" pointing to your FastAPI app
        host="0.0.0.0",   # Listen on all network interfaces
        port=8000,         # Port number
        reload=True        # Automatically restart server when code changes
    )