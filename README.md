# EventMate – AI-Powered Smart Event Management Assistant

## 1. Project Overview

EventMate is an AI-powered event management web application developed using Python Flask, MySQL, and Google Gemini API.

The application helps users discover events, view event details, book tickets, manage bookings, and receive assistance through an AI-powered chatbot.

It also provides an Admin Dashboard that allows authorized administrators to manage events, monitor bookings, view users, and track event activities.

## 2. Project Objectives

- To provide a simple platform for discovering and managing events.
- To allow users to register, log in, and book event tickets.
- To provide booking cancellation and seat availability management.
- To integrate an AI chatbot for user assistance.
- To provide administrators with event management and dashboard facilities.
- To maintain secure user authentication and role-based access.

## 3. Features

### User Features

- User registration and login.
- Secure password hashing.
- Browse and view available events.
- View event details, including date, time, location, price, and available seats.
- Book event tickets.
- View personal booking history.
- Cancel confirmed bookings.
- Receive AI chatbot assistance.

### Admin Features

- Admin login and role-based access.
- Add new events.
- Cancel existing events.
- Manage event information.
- View registered users.
- Monitor bookings and payment records.
- View dashboard statistics such as total events, users, bookings, and available seats.

### AI Chatbot Features

- Integrated Google Gemini API.
- Answers event-related questions.
- Provides event booking and cancellation guidance.
- Helps users understand website features.
- Provides relevant assistance based on user questions.
- Supports English, Tamil, and Tanglish responses.
- Applies role-based access restrictions for user-specific and admin information.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| MySQL | Database management |
| HTML | Web page structure |
| CSS | Website styling |
| JavaScript | Client-side interactions |
| Google Gemini API | AI chatbot integration |
| Flask-MySQLdb | Flask and MySQL connectivity |
| Werkzeug | Password hashing and security |
| python-dotenv | Environment variable management |

## 5. Project Architecture

EventMate follows a web-based application architecture.

1. Frontend: HTML, CSS, and JavaScript provide the user interface.
2. Backend: Python Flask handles application logic, authentication, bookings, and chatbot requests.
3. Database: MySQL stores users, events, bookings, and payments.
4. AI Integration: Google Gemini API generates chatbot responses.

## 6. Database Design

Database Name: `event_management_db`

The application uses the following four tables:

### Users
Stores user registration details, login information, and roles.

### Events
Stores event names, descriptions, categories, dates, times, locations, ticket prices, and seat availability.

### Bookings
Stores booking details, ticket quantities, total amounts, and booking status.

### Payments
Stores demo payment methods, amounts, payment status, and transaction references.

## 7. Installation and Setup

### Prerequisites

- Python 3.x
- MySQL Server
- MySQL Workbench
- Visual Studio Code or another code editor
- Google Gemini API key

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### Step 2: Open the Project Folder

```bash
cd AI_Event_Management_Assistant
```

### Step 3: Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 4: Activate the Virtual Environment

For Windows:

```bash
.venv\Scripts\activate
```

### Step 5: Install Required Packages

```bash
pip install -r requirements.txt
```

### Step 6: Create the MySQL Database

Open MySQL Workbench and execute:

```sql
CREATE DATABASE event_management_db;
```

Select the database and import the SQL backup provided in the `database` folder.

### Step 7: Configure Environment Variables

Create a `.env` file in the project root directory and configure the required values.

Example:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Configure the MySQL connection details in `config.py` according to your local MySQL setup.

**Note:** Do not upload `.env`, API keys, passwords, or private credentials to GitHub.

### Step 8: Run the Application

```bash
python app.py
```

Open the local application URL displayed in the terminal, usually:

```text
http://127.0.0.1:5000/
```

## 8. AI Agent Integration

EventMate uses the Google Gemini API to provide intelligent chatbot assistance.

The chatbot processes user questions and generates relevant responses about events, bookings, cancellations, and application features.

The application also uses database interactions and role-based access control to restrict access to user-specific and administrative information.

## AI Agent Workflows

The EventMate AI Agent supports the following three main workflows:

### 1. Event Information Assistance
- Understands user questions about events.
- Retrieves event information from the MySQL database.
- Provides available event details such as name, date, time, location, price, and available seats.
- Displays only active events.

### 2. Booking Assistance
- Helps users understand the event booking process.
- Uses the logged-in user's session to identify the user.
- Retrieves booking information from the MySQL database.
- Provides booking-related information while respecting user access permissions.

### 3. Administrative Assistance
- Supports authorized administrators with event and platform information.
- Checks the user's role before providing administrative information.
- Retrieves relevant statistics from the database, such as users, bookings, and payments.
- Prevents normal users from accessing administrator-only information.

### Database and Tool Interactions
The AI Agent interacts with the MySQL database to retrieve event details, booking information, and administrative statistics. Role-based access checks help protect private user information.

## Testing

The EventMate application was tested to verify its main functionalities, AI Agent responses, and security controls.

### Functional Testing
- User registration and login.
- Viewing active events.
- Booking event tickets.
- Cancelling bookings and restoring available seats.
- Admin event management.
- Demo payment processing.

### AI Agent Testing
- Event information queries.
- Booking-related queries.
- Administrative queries.
- Missing or unclear user information.
- Invalid and unsupported requests.
- API failure and fallback handling.
- Multi-step user requests.

### Security Testing
- Role-based access control.
- Restricting normal users from accessing admin information.
- Protecting private user information.
- Validating user inputs.

Testing results are documented in the project's final test report. Only executed test cases are marked as passed.

## Website and AI Agent Integration

The EventMate AI Agent is integrated into the Flask web application using the Google Gemini API.

### Integration Process
1. The user enters a question through the chatbot interface.
2. The Flask backend receives the message.
3. The application identifies the user's session and role when required.
4. The Gemini API processes the question and generates a response.
5. When database information is required, the application retrieves relevant data from MySQL.
6. The chatbot displays the response to the user.

### Error Handling
- Handles invalid or unclear user requests.
- Provides fallback responses when the AI service is unavailable.
- Does not claim that a booking or cancellation is successful without database confirmation.

### Privacy and Access Control
- User-specific information is restricted based on login sessions.
- Administrative information is available only to authorized administrators.
- API credentials are stored in environment variables and are not included in public source code.

## 9. Payment Information

EventMate includes a demonstration payment module with the following payment methods:

- UPI
- Debit Card
- Credit Card
- Net Banking

**Important:** Payments are simulated for project demonstration purposes. No real financial transactions or payment gateway processing are involved.

## 10. Security Features

- Password hashing using Werkzeug.
- Session-based user authentication.
- Role-based access control.
- Admin-only management operations.
- User-specific booking and profile access restrictions.
- Environment variables for sensitive API credentials.

## 11. Project Folder Structure
AI_Event_Management_Assistant/
│
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── database/
│   └── event_management_db.sql
│
├── templates/
│
└── static/
    ├── css/
    ├── js/
    └── images/

*Note: The folder structure above is a general representation. The actual project structure may vary.*

## 12. Future Enhancements

- Integration with a real payment gateway.
- Email and SMS booking notifications.
- Advanced event recommendation features.
- Improved chatbot capabilities.
- Event feedback and rating system.

## 13. Conclusion

EventMate provides an integrated event management solution with event discovery, ticket booking, booking management, administrative facilities, and AI-powered chatbot assistance.

The project demonstrates the practical integration of Python Flask, MySQL, and Google Gemini API in a web-based application.

---

**Project Name:** EventMate – AI-Powered Smart Event Management Assistant

**Developed By:** K. Santhiya

**Internship Organization:** Vetri IT Systems