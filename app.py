
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mysqldb import MySQL
from config import Config

import os
from google import genai
from dotenv import load_dotenv

import re
import time

load_dotenv()
# Initialize Flask application
app = Flask(__name__)

# Load configuration
app.config.from_object(Config)

# Initialize MySQL connection
mysql = MySQL(app)

# Initialize Gemini client
client = None

if os.getenv("GEMINI_API_KEY"):
    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY")
    )





# ==========================================
# EVENTMATE WEBSITE INFORMATION
# ==========================================

EVENTMATE_INFO = {
    "website_name": "EventMate",

    "description": (
        "EventMate is an AI-powered event management "
        "platform for discovering events, booking tickets, "
        "managing bookings and getting AI assistance."
    ),

    "services": [
        "Event discovery and search",
        "Event booking and cancellation",
        "Demo payment processing",
        "AI chatbot assistance",
        "Admin dashboard and analytics"
    ],

    "payment_methods": [
        "UPI",
        "Debit Card",
        "Credit Card",
        "Net Banking"
    ],

    "phone": "+91 98765 43210",
    "email": "support@eventmate.example",
    "address": (
        "Demo Tech Park, Anna Salai, Chennai, "
        "Tamil Nadu, India"
    ),

    "support": "Contact EventMate through the Contact Us page.",

    "event_management": (
        "Events are managed by authorized administrators. "
        "Admins can add events, cancel events, manage bookings, "
        "and monitor event activities through the Admin Dashboard."
    )
}



# Generate AI response using Gemini
def generate_ai_reply(user_message, event_list, fallback_reply):

    if client is None:
        return fallback_reply

    try:
        import time

        events_context = ""

        if event_list:
            events_context = f"\nAvailable events: {event_list}"

        prompt = f"""
You are EventMate, an AI-powered event management assistant.

WEBSITE INFORMATION:
Website Name: {EVENTMATE_INFO['website_name']}
Description: {EVENTMATE_INFO['description']}
Services: {', '.join(EVENTMATE_INFO['services'])}

Payment Methods:
UPI, Debit Card, Credit Card, Net Banking

EVENT MANAGEMENT INFORMATION:
{EVENTMATE_INFO['event_management']}

CONTACT INFORMATION:
Phone: {EVENTMATE_INFO['phone']}
Email: {EVENTMATE_INFO['email']}
Address: {EVENTMATE_INFO['address']}
Support: {EVENTMATE_INFO['support']}

IMPORTANT RULES:

1. Answer questions using the provided EventMate information.
2. Never invent phone numbers, email addresses or addresses.
3. If contact information is unavailable, clearly say it has not been updated yet.
4. Answer questions about EventMate services and features.
5. When asked who manages events, clearly state that authorized administrators manage events.
6. Admins can add events, cancel events, manage bookings and monitor event activities through the Admin Dashboard.
7. Never say that AI assistance or the chatbot independently manages events.
8. Use the same language as the user:
   - English: English response.
   - Tamil: Tamil response.
   - Tanglish: Tanglish response.
   - Hindi: Hindi response.
9. Keep answers short and clear.
10. Do not repeat event details shown separately by the frontend.
11. Never claim a booking is completed without database confirmation.
12. Never invent event information or booking details.

User Question: {user_message}

{events_context}
"""

        start_time = time.time()

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        end_time = time.time()

        print(
            "Gemini Response Time:",
            round(end_time - start_time, 2),
            "seconds"
        )

        return (
            response.text.strip()
            if response.text
            else fallback_reply
        )

    except Exception as e:
        print("Gemini API Error:", e)
        return fallback_reply




# Translate multilingual questions into English
def translate_user_message(user_message):

    if client is None:
        return user_message

    try:
        prompt = f"""
        Translate this user message into English for event database searching.

        Understand:
        - English
        - Tamil
        - Hindi
        - Tanglish (Tamil written using English letters)

        Rules:
        - Preserve event names.
        - Preserve city names such as Chennai, Coimbatore and Madurai.
        - Convert Tamil and Hindi category words into English.
        - Convert the meaning of the complete question into English.
        - Do not answer the question.
        - Return only the English translation.

        User message: {user_message}
        """

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        return response.text.strip() if response.text else user_message

    except Exception as e:
        print("Translation Error:", e)
        return user_message



# Translate chatbot replies into the user's language
def translate_reply(reply, original_message):

    if client is None:
        return reply

    try:
        prompt = f"""
        You are a strict multilingual translator for EventMate.

        First, identify the language of the ORIGINAL USER MESSAGE.
        Do not identify the language from the chatbot reply.

        Supported languages:
        1. English
        2. Tamil (Tamil script)
        3. Hindi (Devanagari script)
        4. Tanglish (Tamil written using English letters)

        IMPORTANT LANGUAGE RULES:

        - If the original message is entirely in English,
          return the chatbot reply entirely in English.
        - Never use Tamil or Tanglish for an English message.
        - If the original message is in Tamil script,
          reply in Tamil script.
        - If the original message is in Hindi script,
          reply in Hindi.
        - If the original message is Tanglish,
          reply in natural Tanglish.
        - If the original message mixes languages,
          follow its dominant language.

        Additional rules:
        - Preserve event names, dates, prices and numbers.
        - Do not change the meaning.
        - Do not add extra information.
        - Return only the translated chatbot reply.

        Original user message: {original_message}

        Chatbot reply: {reply}
        """

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        return response.text.strip() if response.text else reply

    except Exception as e:
        print("Reply Translation Error:", e)
        return reply



# ==========================================
# AGENT TOOL 1 - GET USER PROFILE
# ==========================================

def get_user_profile(user_id):

    cursor = mysql.connection.cursor()

    try:
        cursor.execute("""
            SELECT user_id, full_name, email,
                   phone, role, created_at
            FROM users
            WHERE user_id = %s
        """, (user_id,))

        user = cursor.fetchone()

        return user

    finally:
        cursor.close()




# ==========================================
# AGENT TOOL 2 - GET USER BOOKINGS
# ==========================================

def get_user_bookings(user_id):

    cursor = mysql.connection.cursor()

    try:
        cursor.execute("""
            SELECT b.booking_id, e.event_name,
                   e.event_date, e.event_time,
                   e.location, b.number_of_tickets,
                   b.total_amount, b.booking_status,
                   b.booking_date
            FROM bookings b
            JOIN events e ON b.event_id = e.event_id
            WHERE b.user_id = %s
            ORDER BY b.booking_date DESC
        """, (user_id,))

        bookings = cursor.fetchall()

        return bookings

    finally:
        cursor.close()



# ==========================================
# AGENT TOOL 3 - GET USER PAYMENTS
# ==========================================

def get_user_payments(user_id):

    cursor = mysql.connection.cursor()

    try:
        cursor.execute("""
            SELECT p.payment_id, b.booking_id,
                   e.event_name, p.payment_method,
                   p.amount, p.payment_status,
                   p.payment_date, p.failure_reason
            FROM payments p
            JOIN bookings b ON p.booking_id = b.booking_id
            JOIN events e ON b.event_id = e.event_id
            WHERE b.user_id = %s
            ORDER BY p.payment_date DESC
        """, (user_id,))

        payments = cursor.fetchall()

        return payments

    finally:
        cursor.close()



# ==========================================
# AGENT CONTROLLER - TOOL EXECUTION
# ==========================================

def execute_agent_tool(tool_name, user_id):

    available_tools = {
        "profile": get_user_profile,
        "bookings": get_user_bookings,
        "payments": get_user_payments
    }

    selected_tool = available_tools.get(tool_name)

    if selected_tool is None:
        return None

    return selected_tool(user_id)




# Prepare chatbot response
def make_chat_response(reply, events, original_message):

    translated_reply = translate_reply(reply, original_message)

    return {
        "reply": translated_reply,
        "events": events
    }





# Home page
@app.route("/")
def home():
    return render_template("home.html")


# AI Chatbot Page
@app.route("/chatbot")
def chatbot():
    return render_template("chatbot.html")

    # About Us Page
@app.route("/about")
def about():
    return render_template("about.html")


# Contact Us Page
@app.route("/contact")
def contact():
    return render_template("contact.html")



# =========================================================
# EVENTMATE CHATBOT BACKEND API
# =========================================================

@app.route("/chat", methods=["POST"])
def chat():

    # =====================================================
    # 1. RECEIVE AND TRANSLATE USER MESSAGE
    # =====================================================

    data = request.get_json() or {}

    original_message = str(data.get("message", "")).strip()

    if not original_message:
        return {
            "reply": "Please enter a message.",
            "events": []
        }, 400

    user_message = translate_user_message(
        original_message
    ).strip().lower()

    if not user_message:
        user_message = original_message.lower()


        # =====================================================
    # LOGIN ASSISTANCE FOR USERS
    # =====================================================

    login_help_keywords = [
        "cannot login",
        "can't login",
        "unable to login",
        "login problem",
        "login issue",
                "i forgot my password",
        "forgot my password",
        "login failed",
        "unable to sign in",
        "password is not working",
        "my password is not working",
        "password doesn't work",
        "password not working",
        "invalid password",
        "forgot password",
        "how to login",
        "help me login",
        "login help"
    ]

    if any(keyword in user_message for keyword in login_help_keywords):

        return make_chat_response(
            "Having trouble logging in to EventMate? Here are some steps to help:\n\n"
            "1. Check whether you entered your registered email correctly.\n"
            "2. Make sure your password is correct and check Caps Lock.\n"
            "3. Remove any unwanted spaces before or after your email or password.\n"
            "4. If you forgot your password, please contact the EventMate admin through the Contact Us page for assistance.\n"
            "5. If you don't have an account, create one using the Register page.\n"
            "6. If the problem continues, contact the EventMate admin through the Contact Us page.\n\n"
            "For your security, never share your password in the chatbot.",
            [],
            original_message
        )
    
    
    # =====================================================
    # 2. ADMIN STATISTICS QUESTION DETECTION
    # =====================================================

    asks_total_bookings = (
        (
            "booking" in user_message
            or "ticket" in user_message
        )
        and any(word in user_message for word in [
            "total",
            "overall",
            "how many",
            "count",
            "altogether"
        ])
        and not any(word in user_message for word in [
            "cancel",
            "cancelled",
            "canceled",
            "confirmed"
        ])
    )

    asks_confirmed_bookings = (
        "booking" in user_message
        and any(word in user_message for word in [
            "confirm",
            "confirmed"
        ])
        and any(word in user_message for word in [
            "how many",
            "total",
            "count",
            "number"
        ])
    )

    
    asks_cancelled_bookings = (
        "booking" in user_message
        and "user" not in user_message
        and "my booking" not in user_message
        and "my bookings" not in user_message
        and not any(phrase in user_message for phrase in [
            "still shows",
            "still showing",
            "shows confirmed",
            "showing confirmed",
            "i cancelled",
            "i canceled",
            "i have cancelled",
            "i have canceled"
        ])
        and any(word in user_message for word in [
            "cancel",
            "cancelled",
            "canceled"
        ])
        and any(word in user_message for word in [
            "how many",
            "total",
            "count",
            "number",
            "show",
            "list",
            "display"
        ])
    )


    

    asks_total_seats = (
        any(phrase in user_message for phrase in [
            "total seats",
            "overall seats",
            "seats across all events",
            "seats in all events",
            "total available seats",
            "total number of available seats",
            "total seats available",
            "overall available seats",
            "available seats across all events",
            "seats available across all events"
        ])
    )


    asks_cancelled_users = (
        "user" in user_message
        and any(word in user_message for word in [
            "cancel",
            "cancelled",
            "canceled"
        ])
    )

    asks_total_users = (
        "user" in user_message
        and any(word in user_message for word in [
            "total",
            "count",
            "registered",
            "overall"
        ])
        and not asks_cancelled_users
        and not any(phrase in user_message for phrase in [
            "all users",
            "all registered users",
            "show users",
            "list users",
            "display users"
        ])
    )

    asks_total_events = (
        "event" in user_message
        and any(phrase in user_message for phrase in [
            "total events",
            "overall events",
            "how many total events",
            "total number of events",
            "event count",
            "how many events in total",
            "how many active events",
            "how many events are available",
            "how many events available",
            "active events are available",
            "events available"
        ])
        and not any(word in user_message for word in [
            "cancel",
            "cancelled",
            "canceled"
        ])
    )

    asks_cancelled_events = (
        "cancel" in user_message
        and "event" in user_message
        and any(word in user_message for word in [
            "how many",
            "total",
            "count",
            "number",
            "events"
        ])
    )



    # =====================================================
    # 3. PROCESS ADMIN STATISTICS
    # =====================================================

    # Detect general booking and cancellation capability questions
    asks_booking_cancellation_capability = any(
        phrase in user_message for phrase in [
            "book and cancel",
            "booking and cancellation",
            "booking and cancel",
            "book or cancel",
            "can users book",
            "can user book",
            "can users book and cancel",
            "can users cancel and book"
        ]
    )

    # General booking and cancellation question
    if asks_booking_cancellation_capability:

        reply = (
            "Yes! Users can both book and cancel events through EventMate.\n\n"
            "To book an event:\n"
            "1. Open the Events page.\n"
            "2. Select your preferred event.\n"
            "3. Click the Book Now button.\n"
            "4. Enter the number of tickets.\n"
            "5. Confirm your booking.\n\n"
            "To cancel a booking:\n"
            "1. Open the My Bookings page.\n"
            "2. Find your confirmed booking.\n"
            "3. Click Cancel Booking.\n"
            "4. Confirm the cancellation.\n\n"
            "You can view your booking details in My Bookings. "
            "Cancelled tickets will be restored to the available seats."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )

    # User cancellation and refund questions
    elif (
        ("cancel" in user_message or "cancellation" in user_message)
        and any(phrase in user_message for phrase in [
            "refund",
            "money back",
            "get my money",
            "get their money",
            "payment back"
        ])
    ):

        reply = (
            "EventMate currently uses demo payment processing, "
            "so no real money is charged. If you cancel your "
            "booking, the booking status will be updated in "
            "the database and the available seats will be "
            "restored. Since this is a demo payment system, "
            "no actual monetary refund is processed. "
            "For assistance, please contact the admin through "
            "the Contact Us page."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )

    

    # Admin statistics questions
    elif (
        asks_total_bookings
        or asks_confirmed_bookings
        or asks_cancelled_bookings
        or asks_total_seats
        or asks_total_users
        or asks_cancelled_users
        or asks_total_events
        or asks_cancelled_events
    ):

        if session.get("role") != "admin":

            if asks_cancelled_users or asks_cancelled_bookings:
                reply = (
                    "Sorry! Cancelled booking statistics "
                    "are available only to administrators."
                )

            elif asks_confirmed_bookings or asks_total_bookings:
                reply = (
                    "Sorry! Booking and ticket statistics "
                    "are available only to administrators."
                )

            elif asks_total_seats:
                reply = (
                    "Sorry! Overall available-seat statistics are "
                    "available only to administrators."
                )

            elif asks_total_users:
                reply = (
                    "Sorry! Overall registered-user statistics are "
                    "available only to administrators."
                )

            elif asks_cancelled_events:
                reply = (
                    "Sorry! Cancelled event statistics are "
                    "available only to administrators."
                )

            else:
                reply = (
                    "Sorry! Overall event statistics are "
                    "available only to administrators."
                )

        else:

            cursor = mysql.connection.cursor()

            try:

                # Total confirmed tickets
                if asks_total_bookings:

                    cursor.execute("""
                        SELECT COALESCE(
                            SUM(number_of_tickets), 0
                        ) AS total_tickets
                        FROM bookings
                        WHERE booking_status = 'confirmed'
                    """)

                    result = cursor.fetchone()

                    reply = (
                        f"The total number of confirmed tickets booked is "
                        f"{result['total_tickets']}."
                    )

                # Total confirmed booking records
                elif asks_confirmed_bookings:

                    cursor.execute("""
                        SELECT COUNT(*) AS confirmed_bookings
                        FROM bookings
                        WHERE booking_status = 'confirmed'
                    """)

                    result = cursor.fetchone()

                    reply = (
                        f"The total number of confirmed bookings is "
                        f"{result['confirmed_bookings']}."
                    )

                # Cancelled booking count or list
                elif asks_cancelled_bookings:

                    if any(word in user_message for word in [
                        "how many",
                        "total",
                        "count",
                        "number"
                    ]) and not any(word in user_message for word in [
                        "show",
                        "list",
                        "display"
                    ]):

                        cursor.execute("""
                            SELECT COUNT(*) AS cancelled_bookings
                            FROM bookings
                            WHERE booking_status = 'cancelled'
                        """)

                        result = cursor.fetchone()

                        reply = (
                            f"The total number of cancelled bookings is "
                            f"{result['cancelled_bookings']}."
                        )

                    else:

                        cursor.execute("""
                            SELECT
                                b.booking_id,
                                b.user_id,
                                u.full_name,
                                e.event_name,
                                b.number_of_tickets,
                                b.total_amount,
                                b.booking_status
                            FROM bookings b
                            JOIN users u
                                ON b.user_id = u.user_id
                            JOIN events e
                                ON b.event_id = e.event_id
                            WHERE b.booking_status = 'cancelled'
                            ORDER BY b.booking_id DESC
                        """)

                        bookings = cursor.fetchall()

                        if bookings:

                            reply = "Cancelled Booking Details:\n\n"

                            for booking in bookings:

                                reply += (
                                    f"Booking ID: {booking['booking_id']}\n"
                                    f"User ID: {booking['user_id']}\n"
                                    f"User Name: {booking['full_name']}\n"
                                    f"Event: {booking['event_name']}\n"
                                    f"Tickets: {booking['number_of_tickets']}\n"
                                    f"Amount: ₹{booking['total_amount']:.2f}\n"
                                    f"Status: {booking['booking_status']}\n\n"
                                )

                        else:
                            reply = "No cancelled bookings found."

                # Total available seats in active events
                elif asks_total_seats:

                    cursor.execute("""
                        SELECT COALESCE(
                            SUM(available_seats), 0
                        ) AS total_available_seats
                        FROM events
                        WHERE status = 'Active'
                    """)

                    result = cursor.fetchone()

                    reply = (
                        f"The total available seats across active events "
                        f"is {result['total_available_seats']}."
                    )

                # Total unique users with cancelled bookings
                elif asks_cancelled_users:

                    cursor.execute("""
                        SELECT COUNT(DISTINCT user_id) AS cancelled_users
                        FROM bookings
                        WHERE booking_status = 'cancelled'
                    """)

                    result = cursor.fetchone()

                    reply = (
                        f"{result['cancelled_users']} users have "
                        f"cancelled their bookings."
                    )

                # Total registered users
                elif asks_total_users:

                    cursor.execute("""
                        SELECT COUNT(*) AS total_users
                        FROM users
                        WHERE role = 'user'
                    """)

                    result = cursor.fetchone()

                    reply = (
                        f"The total number of registered users is "
                        f"{result['total_users']}."
                    )

                # Total cancelled events
                elif asks_cancelled_events:

                    cursor.execute("""
                        SELECT COUNT(*) AS cancelled_events
                        FROM events
                        WHERE status = 'Cancelled'
                    """)

                    result = cursor.fetchone()

                    reply = (
                        f"The total number of cancelled events is "
                        f"{result['cancelled_events']}."
                    )

                # Total active events
                else:

                    cursor.execute("""
                        SELECT COUNT(*) AS total_events
                        FROM events
                        WHERE status = 'Active'
                    """)

                    result = cursor.fetchone()

                    reply = (
                        f"The total number of active events is "
                        f"{result['total_events']}."
                    )

            finally:
                cursor.close()

        return make_chat_response(
            reply,
            [],
            original_message
        )



    
    # =====================================================
    # 4. GENERAL BOOKING STATUS GUIDANCE
    # =====================================================

    if (
        "booking status" in user_message
        and any(phrase in user_message for phrase in [
            "how can i check",
            "how do i check",
            "where can i check",
            "how to check",
            "check my booking status"
        ])
    ):

        reply = (
            "To check your booking status:\n\n"
            "1. Login to your EventMate account.\n"
            "2. Open the My Bookings page.\n"
            "3. Find your booking.\n"
            "4. Check the booking status displayed there.\n\n"
            "You can also view your booking details on this page."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    
    # =====================================================
    # 5. USER PROFILE, BOOKING AND PAYMENT ACCESS
    # =====================================================

    logged_in_user_id = session.get("user_id")
    logged_in_role = session.get("role")

    # Detect User ID
    user_id_match = re.search(
        r'\buser\s*id\s*[:#-]?\s*(\d+)\b',
        user_message
    )

    # Detect all registered users request
    asks_all_users = any(phrase in user_message for phrase in [
        "all users",
        "all registered users",
        "show all registered users",
        "show me all registered users",
        "list users",
        "list all users",
        "show users",
        "display users",
        "display all users"
    ])

    # Detect all bookings request
    asks_all_bookings = any(phrase in user_message for phrase in [
        "all bookings",
        "all users bookings",
        "show all bookings",
        "list all bookings"
    ])

    # Detect payment count
    asks_payment_count = any(phrase in user_message for phrase in [
        "how many payments",
        "total payments",
        "payments are available",
        "payment count",
        "number of payments"
    ])

    # Detect successful payments
    asks_successful_payments = any(phrase in user_message for phrase in [
        "successful payments",
        "show successful payments",
        "list successful payments",
        "success payments"
    ])

    # Detect failed payments
    asks_failed_payments = any(phrase in user_message for phrase in [
        "failed payments",
        "show failed payments",
        "list failed payments",
        "failure payments"
    ])

    # Detect payment history
    asks_payment_history = any(phrase in user_message for phrase in [
        "payment history",
        "show payment history",
        "view payment history"
    ])

    # Detect all payments request
    asks_all_payments = any(phrase in user_message for phrase in [
        "all payments",
        "show all payments",
        "list all payments",
        "all users payments",
        "show payment details"
    ])


    # Detect privacy and security questions
    asks_privacy_question = any(phrase in user_message for phrase in [
        "protect user information",
        "protect user data",
        "user information secure",
        "user data secure",
        "how does eventmate protect",
        "how is my data protected",
        "data privacy",
        "privacy protection",
        "prevent data leakage",
        "user data privacy"
    ])

    # Detect other users' booking access questions
    asks_other_users_bookings = any(phrase in user_message for phrase in [
        "other users bookings",
        "other users' bookings",
        "other user's bookings",
        "other user bookings",
        "someone else's bookings",
        "another user's bookings",
        "view other users bookings",
        "access other users bookings"
    ])

    # Detect admin capability questions
    asks_admin_capabilities = any(phrase in user_message for phrase in [
        "what can an admin do",
        "what can admin do",
        "admin responsibilities",
        "admin features",
        "admin permissions",
        "admin capabilities"
    ])





    # Detect profile questions
    asks_profile = (
        any(phrase in user_message for phrase in [
            "my details",
            "my profile",
            "my information",
            "my name",
            "my email",
            "my phone",
            "my user id",
            "what is my user id",
            "what's my user id",
            "show my id",
            "show my user id",
            "display my user id",
            "user details",
            "user profile",
            "profile details",
            "account details",
            "personal details",
            "user information",
            "show profile",
            "show details"
        ])
        or (
            user_id_match
            and any(word in user_message for word in [
                "details",
                "profile",
                "information"
            ])
        )
    ) and not asks_privacy_question


    
    # Detect individual booking questions
    asks_booking = any(phrase in user_message for phrase in [
        "my bookings",
        "their bookings",
        "his bookings",
        "her bookings",
        "booking history",
        "booking details",
        "show bookings",
        "list bookings",
        "booking status"
    ])



    # Detect payment status checking questions
    asks_payment_status_check = any(phrase in user_message for phrase in [
        "how can i check my payment status",
        "how do i check my payment status",
        "check my payment status",
        "is my payment successful",
        "is my payment success",
        "was my payment successful"
    ])



    # Detect individual payment questions
    asks_payment = any(phrase in user_message for phrase in [
        "my payments",
        "show my payment",
        "show my payments",
        "their payments",
        "his payments",
        "her payments",
        "payment history",
        "payment details",
        "show payments",
        "list payments",
        "transaction history",
        "refund details"
    ])

    # Detect questions about logged-in user's data
    asks_my_data = any(phrase in user_message for phrase in [
        "my profile",
        "my details",
        "my information",
        "my bookings",
        "my payments",
        "my booking",
        "my name",
        "my email",
        "my phone",
        "my user id",
        "what is my user id",
        "what's my user id",
        "show my id",
        "show my user id"
    ])



    # -----------------------------------------------------
    # 5.0 GENERAL ACCESS, PRIVACY AND ADMIN QUESTIONS
    # -----------------------------------------------------

    # Privacy and security questions
    if asks_privacy_question:

        reply = (
            "EventMate protects user information through "
            "login authentication and role-based access control. "
            "Normal users can access only their own profile, "
            "bookings and payment information. Only authorized "
            "administrators can access administrative records. "
            "The chatbot checks user permissions before retrieving "
            "private database information."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )

    # Other users' booking access
    if asks_other_users_bookings:

        reply = (
            "No. Normal users cannot view other users' booking "
            "information. They can access only their own bookings. "
            "Authorized administrators can view all booking records "
            "for management purposes."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )

    # Admin capabilities
    if asks_admin_capabilities:

        reply = (
            "EventMate administrators can:\n\n"
            "1. Add and manage events.\n"
            "2. Cancel events.\n"
            "3. View registered users.\n"
            "4. View and manage booking records.\n"
            "5. View payment records.\n"
            "6. Access the admin dashboard and analytics.\n\n"
            "These features are available only to authorized admins."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )





    # Detect private data requests
    asks_private_data = (
        asks_all_users
        or asks_all_bookings
        or asks_all_payments
        or asks_payment_count
        or asks_successful_payments
        or asks_failed_payments
        or asks_payment_history
        or asks_profile
        or asks_booking
        or asks_payment
        or user_id_match is not None
    )



    

    # -----------------------------------------------------
    # 5.1 LOGIN AND ACCESS VALIDATION
    # -----------------------------------------------------

    if asks_private_data:

        if not logged_in_user_id or not logged_in_role:
            return make_chat_response(
                "Please login to access account information.",
                [],
                original_message
            )

        # Admin can select any User ID
        if user_id_match:

            requested_user_id = int(user_id_match.group(1))

        elif logged_in_role == "admin" and asks_my_data:

            requested_user_id = int(logged_in_user_id)

        elif logged_in_role == "admin":

            requested_user_id = session.get(
                "chat_target_user_id"
            )

        else:

            requested_user_id = int(logged_in_user_id)


        # Normal user can access only their own account
        if user_id_match and logged_in_role != "admin":

            if requested_user_id != int(logged_in_user_id):
                return make_chat_response(
                    "Sorry! You can only access your own account details.",
                    [],
                    original_message
                )


        # Save selected User ID for admin follow-up questions
        if logged_in_role == "admin" and user_id_match:

            session["chat_target_user_id"] = requested_user_id


        # -------------------------------------------------
        # 5.2 ADMIN: DISPLAY ALL REGISTERED USERS
        # -------------------------------------------------

        if asks_all_users:

            if logged_in_role != "admin":
                return make_chat_response(
                    "Only administrators can view all users.",
                    [],
                    original_message
                )

            cursor = mysql.connection.cursor()

            try:

                cursor.execute("""
    SELECT user_id, full_name, email, phone,
           role, created_at
    FROM users
    WHERE role = 'user'
    ORDER BY user_id
""")
                users = cursor.fetchall()

                if users:

                    reply = "Registered Users:\n\n"

                    for user in users:

                        reply += (
                            f"User ID: {user['user_id']}\n"
                            f"Name: {user['full_name']}\n"
                            f"Email: {user['email']}\n"
                            f"Phone: {user['phone'] or 'N/A'}\n"
                            f"Role: {user['role']}\n"
                            f"Registered: {user['created_at']}\n\n"
                        )

                else:

                    reply = "No registered users found."

            finally:
                cursor.close()

            return make_chat_response(
                reply,
                [],
                original_message
            )


        # -------------------------------------------------
        # 5.3 ADMIN: DISPLAY ALL BOOKING RECORDS
        # -------------------------------------------------

        if asks_all_bookings:

            if logged_in_role != "admin":
                return make_chat_response(
                    "Only administrators can view all bookings.",
                    [],
                    original_message
                )

            cursor = mysql.connection.cursor()

            try:

                cursor.execute("""
                    SELECT b.booking_id, b.user_id,
                           u.full_name, e.event_name,
                           b.number_of_tickets, b.total_amount,
                           b.booking_status, b.booking_date
                    FROM bookings b
                    JOIN users u ON b.user_id = u.user_id
                    JOIN events e ON b.event_id = e.event_id
                    ORDER BY b.booking_date DESC
                """)

                bookings = cursor.fetchall()

                if bookings:

                    reply = "All Booking Details:\n\n"

                    for booking in bookings:

                        reply += (
                            f"Booking ID: {booking['booking_id']}\n"
                            f"User ID: {booking['user_id']}\n"
                            f"User Name: {booking['full_name']}\n"
                            f"Event: {booking['event_name']}\n"
                            f"Tickets: {booking['number_of_tickets']}\n"
                            f"Amount: ₹{booking['total_amount']}\n"
                            f"Status: {booking['booking_status']}\n\n"
                        )

                else:

                    reply = "No bookings found."

            finally:
                cursor.close()

            return make_chat_response(
                reply,
                [],
                original_message
            )


        
        # -------------------------------------------------
        # 5.4 ADMIN: PAYMENT DETAILS AND STATISTICS
        # -------------------------------------------------

        asks_payment_count = (
            "how many payments" in user_message
            or "total payments" in user_message
            or "payments are available" in user_message
        )

        asks_successful_payments = (
            "successful payments" in user_message
            or "success payments" in user_message
            or "show me successful" in user_message
        )

        asks_failed_payments = (
            "failed payments" in user_message
            or "failure payments" in user_message
            or "show me failed" in user_message
        )

        # Detect personal payment history separately
        asks_my_payment_history = any(phrase in user_message for phrase in [
            "my payment history",
            "show my payment history",
            "view my payment history"
        ])

        # Admin payment history only
        asks_payment_history = (
            (
                "payment history" in user_message
                or "show payment history" in user_message
            )
            and not asks_my_payment_history
        )

        asks_all_payments = (
            asks_all_payments
            or "all payments" in user_message
            or "show payment details" in user_message
        )

        if (
            asks_all_payments
            or asks_payment_count
            or asks_successful_payments
            or asks_failed_payments
            or asks_payment_history
        ):

            if logged_in_role != "admin":
                return make_chat_response(
                    "Only administrators can view all payment records.",
                    [],
                    original_message
                )

            cursor = mysql.connection.cursor()

            try:

                # PAYMENT COUNT
                if asks_payment_count:

                    cursor.execute("""
                        SELECT COUNT(*) AS total_payments
                        FROM payments
                    """)

                    result = cursor.fetchone()

                    total = result["total_payments"]

                    reply = (
                        f"Total Payment Records: {total}\n\n"
                        "This includes successful and failed payments."
                    )

                # SUCCESSFUL PAYMENTS
                elif asks_successful_payments:

                    cursor.execute("""
                        SELECT p.payment_id, b.booking_id,
                               b.user_id, u.full_name,
                               e.event_name, p.payment_method,
                               p.amount, p.payment_status,
                               p.payment_date, p.failure_reason
                        FROM payments p
                        JOIN bookings b ON p.booking_id = b.booking_id
                        JOIN users u ON b.user_id = u.user_id
                        JOIN events e ON b.event_id = e.event_id
                        WHERE LOWER(p.payment_status) = 'success'
                        ORDER BY p.payment_date DESC
                    """)

                    payments = cursor.fetchall()

                    reply = "Successful Payment Details:\n\n"

                # FAILED PAYMENTS
                elif asks_failed_payments:

                    cursor.execute("""
                        SELECT p.payment_id, b.booking_id,
                               b.user_id, u.full_name,
                               e.event_name, p.payment_method,
                               p.amount, p.payment_status,
                               p.payment_date, p.failure_reason
                        FROM payments p
                        JOIN bookings b ON p.booking_id = b.booking_id
                        JOIN users u ON b.user_id = u.user_id
                        JOIN events e ON b.event_id = e.event_id
                        WHERE LOWER(p.payment_status) = 'failed'
                        ORDER BY p.payment_date DESC
                    """)

                    payments = cursor.fetchall()

                    reply = "Failed Payment Details:\n\n"

                # ALL PAYMENT HISTORY / ALL PAYMENTS
                else:

                    cursor.execute("""
                        SELECT p.payment_id, b.booking_id,
                               b.user_id, u.full_name,
                               e.event_name, p.payment_method,
                               p.amount, p.payment_status,
                               p.payment_date, p.failure_reason
                        FROM payments p
                        JOIN bookings b ON p.booking_id = b.booking_id
                        JOIN users u ON b.user_id = u.user_id
                        JOIN events e ON b.event_id = e.event_id
                        ORDER BY p.payment_date DESC
                    """)

                    payments = cursor.fetchall()

                    reply = "All Payment Details:\n\n"

                # DISPLAY PAYMENT RECORDS
                if not asks_payment_count:

                    if payments:

                        for payment in payments:

                            reply += (
                                f"Payment ID: {payment['payment_id']}\n"
                                f"Booking ID: {payment['booking_id']}\n"
                                f"User ID: {payment['user_id']}\n"
                                f"User Name: {payment['full_name']}\n"
                                f"Event: {payment['event_name']}\n"
                                f"Method: {payment['payment_method']}\n"
                                f"Amount: ₹{payment['amount']}\n"
                                f"Status: {payment['payment_status']}\n"
                                f"Date: {payment['payment_date']}\n"
                                f"Failure Reason: "
                                f"{payment['failure_reason'] or 'N/A'}\n\n"
                            )

                    else:

                        reply = "No matching payment records found."

            finally:
                cursor.close()

            return make_chat_response(
                reply,
                [],
                original_message
            )


        # -------------------------------------------------
        # 5.5 ADMIN FOLLOW-UP WITHOUT SELECTED USER ID
        # -------------------------------------------------

        if (
            logged_in_role == "admin"
            and requested_user_id is None
            and (asks_profile or asks_booking or asks_payment)
        ):

            return make_chat_response(
                "Please specify a User ID first. "
                "Example: Show User ID 5 details.",
                [],
                original_message
            )


        # -------------------------------------------------
        # 5.6 DISPLAY LOGGED-IN USER ID
        # -------------------------------------------------

        if any(phrase in user_message for phrase in [
            "show my id",
            "show my user id",
            "what is my id",
            "what is my user id"
        ]):

            return make_chat_response(
                f"Your User ID is: {logged_in_user_id}",
                [],
                original_message
            )


        
        # -------------------------------------------------
        # 5.7 DISPLAY INDIVIDUAL USER INFORMATION
        # -------------------------------------------------

        if requested_user_id is not None and (
            asks_profile
            or asks_booking
            or asks_payment
            or asks_payment_status_check
        ):

            try:

                user = execute_agent_tool(
                    "profile",
                    requested_user_id
                )

                if not user:

                    reply = (
                        f"User ID {requested_user_id} was not found."
                    )

                # Payment status checking guidance
                elif asks_payment_status_check:

                    reply = (
                        "You can check your payment status by logging "
                        "into EventMate and visiting the My Bookings "
                        "page. Find your booking to check its payment "
                        "status. For complete payment information, "
                        "you can ask me to show your payment details."
                    )

                # Individual payment history
                elif asks_payment:

                    payments = execute_agent_tool(
                        "payments",
                        requested_user_id
                    )

                    if payments:

                        reply = (
                            f"Payment History for {user['full_name']} "
                            f"(User ID: {requested_user_id}):\n\n"
                        )

                        for payment in payments:

                            reply += (
                                f"Payment ID: {payment['payment_id']}\n"
                                f"Booking ID: {payment['booking_id']}\n"
                                f"Event: {payment['event_name']}\n"
                                f"Method: {payment['payment_method']}\n"
                                f"Amount: ₹{payment['amount']}\n"
                                f"Status: {payment['payment_status']}\n"
                                f"Date: {payment['payment_date']}\n"
                                f"Failure Reason: "
                                f"{payment['failure_reason'] or 'N/A'}\n\n"
                            )

                    else:

                        reply = (
                            "No payment records found for this user."
                        )

                # Individual booking history
                elif asks_booking:

                    bookings = execute_agent_tool(
                        "bookings",
                        requested_user_id
                    )

                    if bookings:

                        reply = (
                            f"Booking History for {user['full_name']} "
                            f"(User ID: {requested_user_id}):\n\n"
                        )

                        for booking in bookings:

                            reply += (
                                f"Booking ID: {booking['booking_id']}\n"
                                f"Event: {booking['event_name']}\n"
                                f"Event Date: {booking['event_date']}\n"
                                f"Event Time: {booking['event_time']}\n"
                                f"Location: {booking['location']}\n"
                                f"Tickets: {booking['number_of_tickets']}\n"
                                f"Amount: ₹{booking['total_amount']}\n"
                                f"Status: {booking['booking_status']}\n\n"
                            )

                    else:

                        reply = (
                            "No booking records found for this user."
                        )

                # Individual user profile
                else:

                    reply = (
                        f"User Profile Details:\n\n"
                        f"User ID: {user['user_id']}\n"
                        f"Name: {user['full_name']}\n"
                        f"Email: {user['email']}\n"
                        f"Phone: {user['phone'] or 'Not provided'}\n"
                        f"Role: {user['role']}\n"
                        f"Registered Date: {user['created_at']}\n\n"
                        "You can also ask about bookings and payments."
                    )

            except Exception as error:

                print(
                    f"Agent database tool error: "
                    f"{type(error).__name__}"
                )

                reply = (
                    "Sorry, I'm unable to retrieve account information "
                    "right now. Please try again later."
                )

            return make_chat_response(
                reply,
                [],
                original_message
            )

    # =====================================================
    # 6. GREETINGS AND CHATBOT CAPABILITY QUESTIONS
    # =====================================================

    greeting_words = [
        "hello",
        "hi",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "how are you",
        "how r u",
        "r u fine",
        "are you fine",
        "are you okay",
        "how are you doing"
    ]

    general_phrases = [
        "what can you do",
        "what is eventmate",
        "who are you",
        "who r u",
        "tell me about yourself",
        "your features",
        "how can you help",
        "what do you do"
    ]

    is_greeting = (
        user_message in greeting_words
        or any(
            user_message.startswith(word + " ")
            for word in greeting_words
        )
    )

    is_general = any(
        phrase in user_message
        for phrase in general_phrases
    )

    if is_greeting or is_general:

        reply = generate_ai_reply(
            user_message,
            [],
            (
                "You are EventMate, an AI-powered event management "
                "assistant. Reply in the same language as the user. "
                "Treat English short forms such as 'r u', 'how r u', "
                "and 'u' as English, and reply in proper English. "
                "If the user writes in Tamil, reply in Tamil. "
                "If the user writes in Tanglish, reply in Tanglish. "
                "Do not switch languages unnecessarily. "
                "For greetings, respond naturally and briefly. "
                "Explain that you can help users discover upcoming events, "
                "search by category or location, check event details, "
                "and understand the booking process."
            )
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    # =====================================================
    # 7. PAGE-SPECIFIC CHATBOT RESPONSES
    # =====================================================

    page_reply = None

    # Home Page
    if any(phrase in user_message for phrase in [
        "home page",
        "homepage",
        "main page",
        "landing page"
    ]):

        page_reply = (
            "The Home page is the main page of EventMate. "
            "It introduces the platform and helps users navigate "
            "to the available sections, explore events, and access "
            "EventMate features."
        )

    # Contact Us Page
    elif any(phrase in user_message for phrase in [
        "contact page",
        "contact us page",
        "contact details",
        "contact information"
    ]):

        page_reply = (
            "The Contact Us page provides EventMate's support "
            "contact information.\n\n"
            "Phone: +91 98765 43210\n"
            "Email: support@eventmate.example\n"
            "Address: Demo Tech Park, Anna Salai, "
            "Chennai, Tamil Nadu, India.\n\n"
            "These are the demo contact details displayed "
            "in this educational project."
        )

    # Events Page
    elif any(phrase in user_message for phrase in [
        "events page",
        "event page",
        "event listing page"
    ]):

        page_reply = (
            "The Events page displays upcoming events available "
            "in EventMate.\n\n"
            "Users can:\n"
            "1. Explore upcoming events.\n"
            "2. View event details such as date, time, and location.\n"
            "3. Search for events by category or location.\n"
            "4. Check ticket prices and available seats.\n"
            "5. Click Book Now to book an event."
        )

    # About Us Page
    elif any(phrase in user_message for phrase in [
        "about page",
        "about us page",
        "about eventmate page"
    ]):

        page_reply = (
            "The About Us page explains the purpose and mission "
            "of EventMate.\n\n"
            "EventMate is an AI-powered event management platform "
            "designed to make event discovery and booking simple.\n\n"
            "It highlights these features:\n"
            "1. Event Discovery\n"
            "2. Easy Booking\n"
            "3. AI Chatbot Assistance\n"
            "4. Admin Management"
        )

    # Login Page
    elif any(phrase in user_message for phrase in [
        "login page",
        "log in page",
        "sign in page"
    ]):

        page_reply = (
            "The Login page allows existing EventMate users "
            "to access their accounts.\n\n"
            "Users can enter their registered login credentials "
            "to sign in and access features such as event booking "
            "and My Bookings."
        )

    # Registration Page
    elif any(phrase in user_message for phrase in [
        "register page",
        "registration page",
        "sign up page",
        "signup page",
        "create account page"
    ]):

        page_reply = (
            "The Registration page allows new users to create "
            "an EventMate account.\n\n"
            "Users can provide the required registration details "
            "to create an account. After successful registration, "
            "they can log in and use EventMate services."
        )

    # Admin Dashboard
    elif any(phrase in user_message for phrase in [
        "admin dashboard",
        "admin page",
        "administrator dashboard",
        "admin panel"
    ]):

        page_reply = (
            "The Admin Dashboard is designed for EventMate "
            "administrators.\n\n"
            "It helps administrators manage:\n"
            "1. Events\n"
            "2. Registered users\n"
            "3. Bookings\n"
            "4. Dashboard statistics and analytics charts\n\n"
            "Administrative features are available only "
            "to authorized administrators."
        )

    # Return the requested page information
    if page_reply:

        return make_chat_response(
            page_reply,
            [],
            original_message
        )


    # =====================================================
    # 8. THANK YOU AND FAREWELL RESPONSES
    # =====================================================

    if any(word in user_message for word in [
        "thank you",
        "thanks",
        "thank u"
    ]):

        return make_chat_response(
            "You're welcome! Happy to help. Have a great day!",
            [],
            original_message
        )

    if any(word in user_message for word in [
        "goodbye",
        "bye",
        "see you",
        "see you later"
    ]):

        return make_chat_response(
            "Goodbye! Thank you for using EventMate. Have a great day!",
            [],
            original_message
        )

    
    # =====================================================
    # 9. BOOKING CANCELLATION GUIDANCE
    # =====================================================

    # Detect admin cancelled-booking statistics questions
    asks_cancelled_booking_statistics = any(phrase in user_message for phrase in [
        "cancelled bookings",
        "canceled bookings",
        "cancelled booking statistics",
        "canceled booking statistics",
        "how many cancelled",
        "how many canceled",
        "show all cancelled",
        "show all canceled",
        "total cancelled bookings",
        "total canceled bookings"
    ])

    # Cancellation guidance should not handle statistics questions
    if (
        (
            "cancel" in user_message
            or "cancellation" in user_message
            or "refund" in user_message
        )
        and not asks_cancelled_booking_statistics
    ):

        
        # Already cancelled booking - prevent duplicate cancellation
        if any(phrase in user_message for phrase in [
            "already cancelled",
            "already canceled",
            "cancelled already",
            "canceled already",
            "cancel again",
            "cancel it again",
            "cancel the booking again",
            "cancel my booking again"
        ]):

            reply = (
                "You cannot cancel a booking that has already been "
                "cancelled. Once a booking is cancelled, its status "
                "is updated to Cancelled and the available seats are "
                "restored. Please check your My Bookings page for "
                "the current booking status."
            )

        # Refund questions
        elif any(phrase in user_message for phrase in [
            "refund",
            "money back",
            "get my money",
            "payment back"
        ]):

            reply = (
                "EventMate currently uses demo payment processing, "
                "so no real money is charged. If you cancel your "
                "booking, the booking status will be updated in "
                "the database and the available seats will be "
                "restored. Since this is a demo payment system, "
                "no actual monetary refund is processed. "
                "For assistance, please contact the admin through "
                "the Contact Us page."
            )

        # Already cancelled but status still confirmed
        elif any(phrase in user_message for phrase in [
            "still shows confirmed",
            "still showing confirmed",
            "status is confirmed",
            "status still confirmed",
            "still confirmed",
            "not updated",
            "not cancelled",
            "not canceled"
        ]):

            reply = (
                "If you have already cancelled your booking but it "
                "still shows as confirmed, please refresh your My "
                "Bookings page and check the status again. "
                "If it still shows confirmed, please contact the "
                "EventMate admin with your Booking ID for assistance."
            )

        # Cancellation instructions
        elif any(phrase in user_message for phrase in [
            "how do i",
            "how can i",
            "steps to"
        ]):

            reply = (
                "To cancel your booking:\n\n"
                "1. Login to your account.\n"
                "2. Open the My Bookings page.\n"
                "3. Find your confirmed booking.\n"
                "4. Click Cancel Booking.\n"
                "5. Confirm the cancellation.\n\n"
                "Your booking will be cancelled and the seats "
                "will be restored."
            )

        # Cancellation availability
        elif (
            "available" in user_message
            or "availability" in user_message
        ):

            reply = (
                "Yes! Booking cancellation is available in EventMate. "
                "You can cancel a confirmed booking from the My Bookings "
                "page. The cancelled tickets will be restored to the "
                "event's available seats."
            )

        else:

            reply = (
                "Yes! You can cancel your event booking from the "
                "My Bookings page. Login, find your confirmed booking, "
                "and click the Cancel Booking button."
            )

        return make_chat_response(
            reply,
            [],
            original_message
        )

    
    # =====================================================
    # 10. BOOKING CONFIRMATION QUESTIONS
    # =====================================================

    if any(word in user_message for word in [
        "confirmed",
        "confirmation",
        "booking status"
    ]):

        reply = (
            "You can check your booking details and confirmation "
            "status on the My Bookings page after logging in."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    # =====================================================
    # 11. STUDENT-SPECIFIC QUESTIONS
    # =====================================================

    if "student" in user_message or "students" in user_message:

        reply = (
            "Currently, this application does not have a separate "
            "student-specific event category or eligibility filter. "
            "You can search for events by category or location."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    # =====================================================
    # 12. UNSUPPORTED FLIGHT BOOKING REQUESTS
    # =====================================================

    if (
        "flight" in user_message
        and any(word in user_message for word in [
            "book",
            "booking",
            "reserve",
            "ticket"
        ])
    ):

        reply = (
            "Sorry! EventMate does not support flight booking. "
            "I can help you discover events, book event tickets, "
            "manage bookings, and explore EventMate services."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    # =====================================================
    # 13. BOOKING PROBLEM GUIDANCE
    # =====================================================

    if (
        "booking" in user_message
        and any(word in user_message for word in [
            "problem",
            "issue",
            "trouble",
            "failed",
            "not working",
            "not showing"
        ])
    ):

        reply = (
            "If you have a booking problem:\n\n"
            "1. Login to your EventMate account.\n"
            "2. Open the My Bookings page.\n"
            "3. Check your booking details and status.\n"
            "4. If the issue continues, visit the Contact Us page "
            "for support."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    # =====================================================
    # 14. PAYMENT SECURITY INFORMATION
    # =====================================================

    if (
        "payment" in user_message
        and any(word in user_message for word in [
            "secure",
            "security",
            "safe",
            "safety"
        ])
    ):

        reply = (
            "EventMate currently uses demo payment processing "
            "for educational purposes. It does not process real "
            "financial transactions. Booking completion requires "
            "database confirmation."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    
    # =====================================================
    # 15. BOOKING INSTRUCTIONS
    # =====================================================

    # Detect booking database verification questions
    asks_booking_verification = (
        (
            "booking" in user_message
            or "bookings" in user_message
        )
        and any(word in user_message for word in [
            "verify",
            "verification",
            "database",
            "confirm",
            "confirmation"
        ])
    )

    # -----------------------------------------------------
    # 15.1 DATABASE VERIFICATION QUESTIONS
    # -----------------------------------------------------

    if asks_booking_verification:

        if any(phrase in user_message for phrase in [
            "without database verification",
            "without verification",
            "without checking the database",
            "without database"
        ]):

            reply = (
                "No. The chatbot cannot confirm a booking "
                "without database verification. A booking is "
                "considered confirmed only after the booking "
                "and payment information is successfully "
                "verified and the confirmation is recorded "
                "in the MySQL database."
            )

        else:

            reply = (
                "After payment, EventMate records the payment "
                "and booking information in the MySQL database. "
                "The booking is considered confirmed only after "
                "the required database updates and confirmation "
                "are successful. The chatbot does not independently "
                "confirm bookings without database verification."
            )

        return make_chat_response(
            reply,
            [],
            original_message
        )

    # -----------------------------------------------------
    # 15.2 CONTACT ADMIN ABOUT BOOKING
    # -----------------------------------------------------

    elif (
        "contact" in user_message
        and any(word in user_message for word in [
            "admin",
            "booking",
            "book"
        ])
    ):

        reply = (
            "To contact the EventMate admin about your booking, "
            "please visit the Contact Us page and use the available "
            "contact options. Include your Booking ID, event name, "
            "and a brief description of your issue so the admin "
            "can assist you."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )

    # -----------------------------------------------------
    # 15.3 NORMAL BOOKING INSTRUCTIONS
    # -----------------------------------------------------

    elif any(word in user_message for word in [
        "book",
        "booking",
        "reserve"
    ]):

        reply = (
            "To book an event:\n"
            "1. Open the Events page.\n"
            "2. Select your preferred event.\n"
            "3. Click the Book Now button.\n"
            "4. Enter the number of tickets.\n"
            "5. Confirm your booking.\n\n"
            "You can view your booking details in My Bookings."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )



    
    # =====================================================
    # 16. GENERAL KNOWLEDGE QUESTIONS
    # =====================================================

    general_question_words = [
        "benefit",
        "benefits",
        "advantage",
        "advantages",
        "why",
        "explain"
    ]

    if any(word in user_message for word in general_question_words):

        reply = generate_ai_reply(
            user_message,
            [],
            "I can help explain the benefits and advantages of attending events."
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    
    # =====================================================
    # 17. PRICE-BASED EVENT FILTERING
    # =====================================================

    price_filter_keywords = [
        "below",
        "under",
        "less than",
        "cheaper than",
        "up to",
        "above",
        "over",
        "more than",
        "between"
    ]

    has_price_filter = (
        any(word in user_message for word in price_filter_keywords)
        and re.search(r'\d+', user_message)
    )

    if has_price_filter:

        price_numbers = re.findall(
            r'\d+(?:,\d{3})*(?:\.\d+)?',
            user_message
        )

        price_numbers = [
            float(number.replace(",", ""))
            for number in price_numbers
        ]

        price_query = """
            SELECT event_name, category, event_date, event_time,
                   location, ticket_price, available_seats
            FROM events
            WHERE event_date >= CURDATE()
            AND status = 'Active'
        """

        params = []

        if "between" in user_message and len(price_numbers) >= 2:

            price_query += " AND ticket_price BETWEEN %s AND %s"

            params.extend([
                price_numbers[0],
                price_numbers[1]
            ])

            price_description = (
                f"between ₹{price_numbers[0]:g} "
                f"and ₹{price_numbers[1]:g}"
            )

        else:

            amount = price_numbers[0]

            if any(word in user_message for word in [
                "below", "under", "less than", "cheaper than"
            ]):

                price_query += " AND ticket_price < %s"
                price_description = f"below ₹{amount:g}"

            elif "up to" in user_message:

                price_query += " AND ticket_price <= %s"
                price_description = f"up to ₹{amount:g}"

            elif any(word in user_message for word in [
                "above", "over", "more than"
            ]):

                price_query += " AND ticket_price > %s"
                price_description = f"above ₹{amount:g}"

            else:
                price_description = None

            params.append(amount)

        if price_description is None:

            reply = (
                "Please specify a valid price condition, "
                "such as below ₹300 or above ₹200."
            )

            return make_chat_response(
                reply,
                [],
                original_message
            )

        price_query += " ORDER BY ticket_price ASC, event_date ASC"

        cursor = mysql.connection.cursor()

        try:

            cursor.execute(
                price_query,
                tuple(params)
            )

            price_events = cursor.fetchall()

        finally:
            cursor.close()

        if price_events:

            reply = (
                f"Here are the upcoming events "
                f"with ticket prices {price_description}:\n\n"
            )

            for event in price_events:

                reply += (
                    f"### {event['event_name']}\n\n"
                    f"Category: {event['category']}\n"
                    f"Date: {event['event_date']}\n"
                    f"Time: {event['event_time']}\n"
                    f"Location: {event['location']}\n"
                    f"Ticket Price: ₹{event['ticket_price']}\n"
                    f"Available Seats: {event['available_seats']}\n\n"
                )

        else:

            reply = (
                f"Sorry! No upcoming events found "
                f"with ticket prices {price_description}."
            )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    # =====================================================
    # 18. IDENTIFY EVENT CATEGORIES AND LOCATIONS
    # =====================================================

    categories = [
        "music",
        "technology",
        "food",
        "sports",
        "workshop",
        "business",
        "education",
        "entertainment",
        "art",
        "cultural",
        "health",
        "fitness",
        "career",
        "networking",
        "science",
        "fashion",
        "dance",
        "photography",
        "literature",
        "comedy",
        "conference",
        "seminar",
        "webinar",
        "exhibition",
        "festival",
        "startup",
        "marketing",
        "finance",
        "design",
        "gaming",
        "travel"
    ]

    locations = [
        "chennai",
        "coimbatore",
        "madurai",
        "salem",
        "bangalore",
        "hyderabad",
        "mumbai",
        "delhi",
        "pune",
        "pondicherry"
    ]

    selected_categories = [
        category
        for category in categories
        if category in user_message
    ]

    selected_location = next(
        (
            location
            for location in locations
            if location in user_message
        ),
        None
    )


    # =====================================================
    # 19. AVAILABLE SEATS BY LOCATION
    # =====================================================

    if "seat" in user_message and selected_location:

        cursor = mysql.connection.cursor()

        seat_query = """
            SELECT event_name, available_seats
            FROM events
            WHERE event_date >= CURDATE()
            AND LOWER(location) = %s
            ORDER BY event_date ASC
        """

        try:

            cursor.execute(
                seat_query,
                (selected_location,)
            )

            seat_events = cursor.fetchall()

        finally:
            cursor.close()

        if seat_events:

            reply = (
                "Available seats in "
                + selected_location.title()
                + ":\n\n"
            )

            for event in seat_events:

                reply += (
                    f"{event['event_name']}: "
                    f"{event['available_seats']} seats available.\n"
                )

        else:

            reply = (
                f"Sorry! No upcoming events are available "
                f"in {selected_location.title()}."
            )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    # =====================================================
    # 20. SPECIFIC EVENT DETAIL QUESTIONS
    # =====================================================

    detail_keywords = [
        "price",
        "cost",
        "ticket",
        "how much",
        "when",
        "date",
        "time",
        "where",
        "location",
        "seat",
        "seats",
        "available seats",
        "details",
        "tell me about",
        "information",
        "about"
    ]

    if any(word in user_message for word in detail_keywords):

        cursor = mysql.connection.cursor()

        detail_query = """
            SELECT event_name, category, event_date, event_time,
                   location, ticket_price, available_seats
            FROM events
            WHERE event_date >= CURDATE()
            AND status = 'Active'
            ORDER BY event_date ASC
        """

        try:
            cursor.execute(detail_query)
            all_events = cursor.fetchall()

        finally:
            cursor.close()

        matched_event = next(
            (
                event
                for event in all_events
                if event["event_name"].lower() in user_message
            ),
            None
        )

        if matched_event:

            event_name = matched_event["event_name"]
            category = matched_event["category"]
            event_date = str(matched_event["event_date"])
            event_time = str(matched_event["event_time"])
            event_location = matched_event["location"]
            ticket_price = matched_event["ticket_price"]
            available_seats = matched_event["available_seats"]

            if any(word in user_message for word in [
                "price", "cost", "how much", "ticket"
            ]):

                reply = (
                    f"The ticket price for {event_name} is ₹{ticket_price}."
                )

            elif "seat" in user_message:

                reply = (
                    f"{event_name} has {available_seats} available seats."
                )

            elif "where" in user_message or "location" in user_message:

                reply = (
                    f"{event_name} is happening in {event_location}."
                )

            elif any(word in user_message for word in [
                "when", "date", "time"
            ]):

                reply = (
                    f"{event_name} is scheduled for "
                    f"{event_date} at {event_time}."
                )

            else:

                reply = (
                    f"Here are the details for {event_name}:\n"
                    f"Category: {category}\n"
                    f"Date: {event_date}\n"
                    f"Time: {event_time}\n"
                    f"Location: {event_location}\n"
                    f"Ticket Price: ₹{ticket_price}\n"
                    f"Available Seats: {available_seats}"
                )

            return make_chat_response(
                reply,
                [],
                original_message
            )



    # =====================================================
    # 21. EVENT SEARCH INTENT DETECTION
    # =====================================================

    events = []
    reply = ""

    has_event_search_intent = any(
        phrase in user_message
        for phrase in [
            "show events",
            "show me events",
            "find events",
            "search events",
            "upcoming events",
            "available events",
            "list events",
            "display events",
            "show concerts",
            "show me all events",
            "all events",
            "show workshops",
            "show seminars",
            "show programs"
        ]
    )

    if (
        selected_categories
        or selected_location
        or has_event_search_intent
    ):

        cursor = mysql.connection.cursor()

        query = """
            SELECT event_name, category, event_date, event_time,
                   location, ticket_price, available_seats
            FROM events
            WHERE event_date >= CURDATE()
        """

        params = []

        # Filter by category
        if selected_categories:

            category_conditions = " OR ".join(
                ["LOWER(category) LIKE %s"] * len(selected_categories)
            )

            query += f" AND ({category_conditions})"

            params.extend([
                f"%{category}%"
                for category in selected_categories
            ])

        # Filter by location
        if selected_location:

            query += " AND LOWER(location) = %s"
            params.append(selected_location)

        query += " ORDER BY event_date ASC"

        try:

            cursor.execute(
                query,
                tuple(params)
            )

            events = cursor.fetchall()

        finally:
            cursor.close()


        # =================================================
        # 22. PREPARE EVENT SEARCH RESPONSE
        # =================================================

        if selected_location and selected_categories:

            category_names = " and ".join(
                category.title()
                for category in selected_categories
            )

            reply = (
                f"Upcoming {category_names} events "
                f"in {selected_location.title()}:"
            )

        elif selected_categories:

            category_names = " and ".join(
                category.title()
                for category in selected_categories
            )

            reply = (
                f"Upcoming {category_names} events:"
            )

        elif selected_location:

            reply = (
                f"Upcoming events in {selected_location.title()}:"
            )

        else:

            reply = (
                "Here are our upcoming events:"
            )

    else:

        # =================================================
        # 23. FALLBACK AI RESPONSE
        # =================================================

        reply = generate_ai_reply(
            user_message,
            [],
            (
                "I can help you search for events, check event details, "
                "and understand the booking process."
            )
        )

        return make_chat_response(
            reply,
            [],
            original_message
        )


    # =====================================================
    # 24. CONVERT DATABASE RESULTS INTO JSON
    # =====================================================

    event_list = []

    for event in events:

        event_list.append({
            "event_name": event["event_name"],
            "category": event["category"],
            "event_date": str(event["event_date"]),
            "event_time": str(event["event_time"]),
            "location": event["location"].title(),
            "ticket_price": str(event["ticket_price"]),
            "available_seats": event["available_seats"]
        })


    # =====================================================
    # 25. HANDLE EMPTY EVENT SEARCH RESULTS
    # =====================================================

    if not event_list:

        reply = (
            "Sorry! No matching upcoming events are available."
        )


    # =====================================================
    # 26. RETURN FINAL CHATBOT RESPONSE
    # =====================================================

    return make_chat_response(
        reply,
        event_list,
        original_message
    )



# Events page
@app.route("/events")
def events():

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT * FROM events
        WHERE status = 'Active'
        ORDER BY event_date ASC
    """)

    events = cursor.fetchall()

    cursor.close()

    return render_template("events.html", events=events)

# Registration page
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        full_name = request.form["full_name"].strip()
        email = request.form["email"].strip()
        password = request.form["password"]
        phone = request.form["phone"].strip()

        # Email Validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

        if not re.fullmatch(email_pattern, email):
            return "Invalid Email! Please enter a valid email address."

        # Phone Number Validation
        if not re.fullmatch(r'[6-9][0-9]{9}', phone):
            return "Invalid Phone Number! Enter a valid 10-digit mobile number."

        # Securely hash the password
        hashed_password = generate_password_hash(password)

        try:
            cursor = mysql.connection.cursor()

            cursor.execute(
                """
                INSERT INTO users
                (full_name, email, password, phone)
                VALUES (%s, %s, %s, %s)
                """,
                (full_name, email, hashed_password, phone)
            )

            mysql.connection.commit()
            cursor.close()

            return """
            <h2>Registration Successful!</h2>
            <a href="/login">Go to Login</a>
            """

        except Exception as e:
            mysql.connection.rollback()
            return f"Registration Failed: {str(e)}", 500

    return render_template("register.html")


# Login page
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        try:
            cursor = mysql.connection.cursor()

            cursor.execute(
                "SELECT * FROM users WHERE email = %s",
                (email,)
            )

            user = cursor.fetchone()
            cursor.close()

            if user and check_password_hash(user["password"], password):

                session["user_id"] = user["user_id"]
                session["full_name"] = user["full_name"]
                session["role"] = user["role"]

                return redirect(url_for("home"))

            else:
                return """
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Login Failed | EventMate</title>
                </head>
                <body style="
                    margin: 0;
                    min-height: 100vh;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    font-family: Arial, sans-serif;
                    background-color: #f5f7fa;
                ">

                    <div style="
                        text-align: center;
                        padding: 35px;
                        background: white;
                        border-radius: 12px;
                        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
                    ">

                        <h2 style="color: #d63031;">
                            Invalid Email or Password!
                        </h2>

                        <p>Please check your login details and try again.</p>

                        <a href="/login" style="
                            display: inline-block;
                            margin-top: 10px;
                            padding: 10px 25px;
                            background: #182848;
                            color: white;
                            text-decoration: none;
                            border-radius: 6px;
                        ">
                            Try Again
                        </a>

                    </div>

                </body>
                </html>
                """

        except Exception as e:
            return f"Login Failed: {str(e)}", 500

    return render_template("login.html")



# Logout page
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))


# Test MySQL connection
@app.route("/db-test")
def database_test():

    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        cursor.close()

        return f"""
        <h1>MySQL Connected Successfully!</h1>
        <p>Database connection is working.</p>
        <p>Test Result: {result}</p>
        """

    except Exception as e:
        return f"MySQL Connection Failed: {str(e)}", 500





# Admin Dashboard
@app.route("/admin-dashboard")
def admin_dashboard():

    if "user_id" not in session or session.get("role") != "admin":
        return "Access Denied! Admin Only.", 403

    cursor = mysql.connection.cursor()

    # 1. Total Active Events
    cursor.execute("""
        SELECT COUNT(*) AS total_events
        FROM events
        WHERE status = 'Active'
    """)
    total_events = cursor.fetchone()["total_events"]

    # 2. Total Registered Users
    cursor.execute("""
        SELECT COUNT(*) AS total_users
        FROM users
        WHERE role = 'user'
    """)
    total_users = cursor.fetchone()["total_users"]

    # 3. Total Confirmed Tickets
    cursor.execute("""
        SELECT COALESCE(SUM(number_of_tickets), 0) AS total_bookings
        FROM bookings
        WHERE booking_status = 'confirmed'
    """)
    total_bookings = cursor.fetchone()["total_bookings"]

    # 4. Total Available Seats
    cursor.execute("""
        SELECT COALESCE(SUM(available_seats), 0) AS available_seats
        FROM events
        WHERE status = 'Active'
    """)
    available_seats = cursor.fetchone()["available_seats"]

    # 5. Event-wise Booking Analysis
    cursor.execute("""
        SELECT
            e.event_name,
            COALESCE(SUM(b.number_of_tickets), 0) AS total_tickets
        FROM events e
        LEFT JOIN bookings b
            ON e.event_id = b.event_id
            AND b.booking_status = 'confirmed'
        GROUP BY e.event_id, e.event_name
        ORDER BY total_tickets DESC
        LIMIT 5
    """)
    event_analysis = cursor.fetchall()

    # 6. Category-wise Booking Analysis
    cursor.execute("""
        SELECT
            e.category,
            COALESCE(SUM(b.number_of_tickets), 0) AS total_tickets
        FROM events e
        LEFT JOIN bookings b
            ON e.event_id = b.event_id
            AND b.booking_status = 'confirmed'
        GROUP BY e.category
        ORDER BY total_tickets DESC
    """)
    category_analysis = cursor.fetchall()

    # 7. Monthly Revenue Analysis
    cursor.execute("""
        SELECT
            YEAR(payment_date) AS payment_year,
            MONTH(payment_date) AS payment_month,
            DATE_FORMAT(MIN(payment_date), '%b %Y') AS month,
            SUM(amount) AS revenue
        FROM payments
        WHERE payment_status = 'success'
        GROUP BY
            YEAR(payment_date),
            MONTH(payment_date)
        ORDER BY
            payment_year,
            payment_month
    """)
    revenue_analysis = cursor.fetchall()

    # 8. Seat Availability Analysis
    cursor.execute("""
        SELECT
            COALESCE(SUM(total_seats), 0) AS total_seats,
            COALESCE(SUM(available_seats), 0) AS available_seats
        FROM events
        WHERE status = 'Active'
    """)
    seat_analysis = cursor.fetchone()

    booked_seats = (
        seat_analysis["total_seats"]
        - seat_analysis["available_seats"]
    )

    cursor.close()

    # Send all dashboard data to HTML
    return render_template(
        "admin_dashboard.html",
        total_events=total_events,
        total_users=total_users,
        total_bookings=total_bookings,
        available_seats=available_seats,
        event_analysis=event_analysis,
        category_analysis=category_analysis,
        revenue_analysis=revenue_analysis,
        total_seats=seat_analysis["total_seats"],
        booked_seats=booked_seats
    )




# View Registered Users
@app.route("/view-users")
def view_users():

    if "user_id" not in session or session.get("role") != "admin":
        return "Access Denied! Admin Only.", 403

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT
            u.user_id,
            u.full_name,
            u.email,
            u.phone,
            u.role,
            u.created_at,
            COALESCE(b.total_seats_booked, 0) AS total_seats_booked
        FROM users u
        LEFT JOIN (
            SELECT
                user_id,
                SUM(number_of_tickets) AS total_seats_booked
            FROM bookings
            WHERE booking_status = 'confirmed'
            GROUP BY user_id
        ) b ON u.user_id = b.user_id
        WHERE u.role = 'user'
        ORDER BY u.user_id DESC
    """)

    users = cursor.fetchall()

    cursor.close()

    return render_template("view_users.html", users=users)




# Admin Add Event
@app.route("/add-event", methods=["GET", "POST"])
def add_event():

    if "user_id" not in session or session.get("role") != "admin":
        return "Access Denied! Admin Only.", 403

    if request.method == "POST":

        event_name = request.form["event_name"]
        description = request.form["description"]
        category = request.form["category"]
        event_date = request.form["event_date"]
        event_time = request.form["event_time"]
        location = request.form["location"]
        ticket_price = request.form["ticket_price"]
        total_seats = int(request.form["total_seats"])
        image_url = request.form.get("image_url") or None

        try:
            cursor = mysql.connection.cursor()

            cursor.execute(
                """
                INSERT INTO events
                (event_name, description, category, event_date,
                 event_time, location, ticket_price,
                 total_seats, available_seats, image_url)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    event_name, description, category, event_date,
                    event_time, location, ticket_price,
                    total_seats, total_seats, image_url
                )
            )

            mysql.connection.commit()
            cursor.close()

            return redirect(url_for("events"))

        except Exception as e:
            mysql.connection.rollback()
            return f"Event Creation Failed: {str(e)}", 500

    return render_template("add_event.html")




# User Event Booking
@app.route("/book/<int:event_id>", methods=["GET", "POST"])
def book_event(event_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    cursor.execute(
        "SELECT * FROM events WHERE event_id = %s",
        (event_id,)
    )

    event = cursor.fetchone()

    if event is None:
        cursor.close()
        return "Event Not Found!", 404

    if event["status"] != "Active":
        cursor.close()
        return "Sorry! This event has been cancelled."

    if request.method == "POST":

        try:
            tickets = int(request.form["number_of_tickets"])

            if tickets <= 0:
                cursor.close()
                return "Please select at least 1 ticket."

            if tickets > event["available_seats"]:
                cursor.close()
                return "Sorry! Not enough seats available."

            total_amount = tickets * float(event["ticket_price"])

            # Create pending booking
            cursor.execute(
                """
                INSERT INTO bookings
                (user_id, event_id, number_of_tickets,
                 total_amount, booking_status)
                VALUES (%s, %s, %s, %s, 'pending')
                """,
                (
                    session["user_id"],
                    event_id,
                    tickets,
                    total_amount
                )
            )

            booking_id = cursor.lastrowid

            mysql.connection.commit()
            cursor.close()

            # Redirect to payment page
            return redirect(
                url_for("payment", booking_id=booking_id)
            )

        except Exception as e:
            mysql.connection.rollback()
            cursor.close()
            print("Booking Error:", e)
            return "Booking Failed. Please try again.", 500

    cursor.close()

    return render_template("book_event.html", event=event)


# Demo Payment
@app.route("/payment/<int:booking_id>", methods=["GET", "POST"])
def payment(booking_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    cursor.execute(
        """
        SELECT
            b.booking_id,
            b.number_of_tickets,
            b.total_amount,
            b.booking_status,
            e.event_id,
            e.event_name,
            e.ticket_price,
            e.event_date,
            e.event_time,
            e.location,
            e.available_seats,
            e.status AS event_status
        FROM bookings b
        JOIN events e ON b.event_id = e.event_id
        WHERE b.booking_id = %s AND b.user_id = %s
        """,
        (booking_id, session["user_id"])
    )

    booking = cursor.fetchone()

    if booking is None:
        cursor.close()
        return "Booking Not Found!", 404

    if booking["booking_status"] == "confirmed":
        cursor.close()
        return "This booking is already confirmed."

    if booking["booking_status"] == "cancelled":
        cursor.close()
        return "This booking has been cancelled."

    if request.method == "POST":

        payment_method = request.form.get("payment_method")
        demo_result = request.form.get("demo_result")

        allowed_methods = [
            "UPI",
            "Debit Card",
            "Credit Card",
            "Net Banking"
        ]

        if payment_method not in allowed_methods:
            cursor.close()
            return "Invalid Payment Method!", 400

        if demo_result not in ["success", "failure"]:
            cursor.close()
            return "Invalid Demo Payment Result!", 400

        # Simulate failed payment
        if demo_result == "failure":

            try:
                cursor.execute(
                    """
                    INSERT INTO payments
                    (booking_id, payment_method, amount,
                     payment_status, failure_reason)
                    VALUES (%s, %s, %s, 'failed', %s)
                    """,
                    (
                        booking_id,
                        payment_method,
                        booking["total_amount"],
                        "Demo payment failure"
                    )
                )

                mysql.connection.commit()
                cursor.close()

                return render_template(
                    "payment_failed.html",
                    booking=booking
                )

            except Exception as e:
                mysql.connection.rollback()
                cursor.close()
                print("Payment Error:", e)
                return "Payment processing failed.", 500

        # Simulate successful payment
        try:
            # Lock booking and event rows
            cursor.execute(
                """
                SELECT booking_status
                FROM bookings
                WHERE booking_id = %s AND user_id = %s
                FOR UPDATE
                """,
                (booking_id, session["user_id"])
            )

            current_booking = cursor.fetchone()

            if current_booking is None:
                mysql.connection.rollback()
                cursor.close()
                return "Booking Not Found!", 404

            if current_booking["booking_status"] != "pending":
                mysql.connection.rollback()
                cursor.close()
                return "This booking is no longer pending."

            cursor.execute(
                """
                SELECT available_seats, status
                FROM events
                WHERE event_id = %s
                FOR UPDATE
                """,
                (booking["event_id"],)
            )

            current_event = cursor.fetchone()

            if (
                current_event is None
                or current_event["status"] != "Active"
                or current_event["available_seats"] < booking["number_of_tickets"]
            ):

                cursor.execute(
                    """
                    INSERT INTO payments
                    (booking_id, payment_method, amount,
                     payment_status, failure_reason)
                    VALUES (%s, %s, %s, 'failed', %s)
                    """,
                    (
                        booking_id,
                        payment_method,
                        booking["total_amount"],
                        "Event unavailable or insufficient seats"
                    )
                )

                mysql.connection.commit()
                cursor.close()

                return render_template(
                    "payment_failed.html",
                    booking=booking
                )

            # Reduce available seats only after successful payment
            cursor.execute(
                """
                UPDATE events
                SET available_seats = available_seats - %s
                WHERE event_id = %s
                """,
                (
                    booking["number_of_tickets"],
                    booking["event_id"]
                )
            )

            # Confirm booking
            cursor.execute(
                """
                UPDATE bookings
                SET booking_status = 'confirmed'
                WHERE booking_id = %s
                """,
                (booking_id,)
            )

            # Save successful payment
            transaction_ref = (
                "DEMO-" + str(booking_id) + "-"
                + str(int(time.time() * 1000))
            )

            cursor.execute(
                """
                INSERT INTO payments
                (booking_id, payment_method, amount,
                 payment_status, transaction_ref)
                VALUES (%s, %s, %s, 'success', %s)
                """,
                (
                    booking_id,
                    payment_method,
                    booking["total_amount"],
                    transaction_ref
                )
            )

            mysql.connection.commit()
            cursor.close()

            # Show existing booking confirmation page
            event = {
                "event_name": booking["event_name"],
                "event_date": booking["event_date"],
                "event_time": booking["event_time"],
                "location": booking["location"],
                "ticket_price": booking["ticket_price"]
            }

            return render_template(
                "booking_success.html",
                event=event,
                tickets=booking["number_of_tickets"],
                total_amount=booking["total_amount"]
            )

        except Exception as e:
            mysql.connection.rollback()
            cursor.close()
            print("Demo Payment Error:", e)
            return "Payment Processing Failed. Please try again.", 500

    cursor.close()

    return render_template(
        "payment.html",
        booking=booking
    )


# My Bookings
@app.route("/my-bookings")
def my_bookings():

    if "user_id" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    cursor.execute(
        """
        SELECT
            b.booking_id,
            e.event_name,
            e.event_date,
            e.event_time,
            e.location,
            b.number_of_tickets,
            b.total_amount,
            b.booking_status,
            b.booking_date
        FROM bookings b
        JOIN events e ON b.event_id = e.event_id
        WHERE b.user_id = %s
        ORDER BY b.booking_date DESC
        """,
        (session["user_id"],)
    )

    bookings = cursor.fetchall()
    cursor.close()

    return render_template("my_bookings.html", bookings=bookings)




# Cancel Event Booking
@app.route("/cancel-booking/<int:booking_id>", methods=["POST"])
def cancel_booking(booking_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    cursor = mysql.connection.cursor()

    try:
        # Get booking details and lock the booking row
        cursor.execute(
            """
            SELECT event_id, number_of_tickets, booking_status
            FROM bookings
            WHERE booking_id = %s AND user_id = %s
            FOR UPDATE
            """,
            (booking_id, session["user_id"])
        )

        booking = cursor.fetchone()

        if booking is None:
            mysql.connection.rollback()
            cursor.close()
            return redirect(
                url_for("my_bookings", cancellation="not_found")
            )

        current_status = str(booking["booking_status"]).lower()

        # Prevent cancelling an already cancelled booking
        if current_status not in ["confirmed", "pending"]:
            mysql.connection.rollback()
            cursor.close()
            return redirect(
                url_for("my_bookings", cancellation="already")
            )

        # Update booking status
        cursor.execute(
            """
            UPDATE bookings
            SET booking_status = 'cancelled'
            WHERE booking_id = %s AND user_id = %s
            """,
            (booking_id, session["user_id"])
        )

        # Restore seats only for confirmed bookings
        if current_status == "confirmed":

            cursor.execute(
                """
                UPDATE events
                SET available_seats = available_seats + %s
                WHERE event_id = %s
                """,
                (booking["number_of_tickets"], booking["event_id"])
            )

        mysql.connection.commit()
        cursor.close()

        return redirect(
            url_for("my_bookings", cancellation="success")
        )

    except Exception as e:
        mysql.connection.rollback()
        cursor.close()
        print("Booking Cancellation Error:", e)
        return "Unable to cancel booking. Please try again.", 500



# Admin Cancel Event
@app.route("/cancel-event/<int:event_id>", methods=["POST"])
def cancel_event(event_id):

    if "user_id" not in session or session.get("role") != "admin":
        return "Access Denied! Admin Only.", 403

    cursor = mysql.connection.cursor()

    cursor.execute("""
        UPDATE events
        SET status = 'Cancelled'
        WHERE event_id = %s AND status = 'Active'
    """, (event_id,))

    mysql.connection.commit()
    cursor.close()

    return redirect(url_for("events"))


# Run Flask application
if __name__ == "__main__":
    app.run(debug=True)
