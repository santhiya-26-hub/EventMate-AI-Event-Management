
document.addEventListener("DOMContentLoaded", function () {

    const chatMessages = document.getElementById("chatMessages");
    const userMessage = document.getElementById("userMessage");
    const sendButton = document.getElementById("sendButton");

    async function sendMessage() {

        const message = userMessage.value.trim();

        if (message === "") {
            return;
        }

        // Display user message
        const userDiv = document.createElement("div");
        userDiv.className = "user-message";
        userDiv.textContent = message;

        chatMessages.appendChild(userDiv);

        userMessage.value = "";
        sendButton.disabled = true;

        try {

            // Send message to Flask backend
            const response = await fetch("/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    message: message
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.reply || "Request failed");
            }

            // Create bot response
            const botDiv = document.createElement("div");
            botDiv.className = "bot-message event-response";

            const replyText = document.createElement("p");
            replyText.textContent = data.reply || "No response received.";

            botDiv.appendChild(replyText);

            // Display individual event cards
            if (data.events && data.events.length > 0) {

                data.events.forEach(function (event) {

                    const card = document.createElement("div");
                    card.className = "event-card";

                    const name = document.createElement("h3");
                    name.textContent = event.event_name;

                    const details = document.createElement("p");

                    details.textContent =
                        "Category: " + (event.category || "N/A") +
                        "\nDate: " + event.event_date +
                        "\nTime: " + event.event_time +
                        "\nLocation: " + event.location +
                        "\nTicket Price: ₹" + event.ticket_price +
                        "\nAvailable Seats: " + event.available_seats;

                    card.appendChild(name);
                    card.appendChild(details);

                    botDiv.appendChild(card);

                });
            }

            chatMessages.appendChild(botDiv);

        } catch (error) {

            const errorDiv = document.createElement("div");
            errorDiv.className = "bot-message";
            errorDiv.textContent = "Sorry! Something went wrong. Please try again.";

            chatMessages.appendChild(errorDiv);

            console.error("Chatbot Error:", error);

        } finally {

            sendButton.disabled = false;
            chatMessages.scrollTop = chatMessages.scrollHeight;

        }
    }

    // Send button click
    sendButton.addEventListener("click", sendMessage);

    // Enter key support
    userMessage.addEventListener("keydown", function (event) {

        if (event.key === "Enter") {
            sendMessage();
        }

    });

});
