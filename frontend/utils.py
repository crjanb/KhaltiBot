def format_chat_history(messages):
    """
    Formats the chat history into a string for downloading.
    
    Args:
        messages (list): List of message dictionaries with 'role' and 'content'.
        
    Returns:
        str: Formatted chat history string.
    """
    formatted_history = "Khalti Bot Chat History\n"
    formatted_history += "=" * 30 + "\n\n"
    
    for message in messages:
        role = message.get("role", "Unknown").capitalize()
        content = message.get("content", "")
        formatted_history += f"{role}:\n{content}\n\n{'-' * 20}\n\n"
        
    return formatted_history
