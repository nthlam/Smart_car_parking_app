# Car Park Backend

This is the backend for a car park management system, built with Node.js, Express, TypeScript, and MongoDB.

## Prerequisites

- [Node.js](https://nodejs.org/) (v14 or later recommended)
- [MongoDB](https://www.mongodb.com/try/download/community)

## Installation

1.  **Clone the repository:**

2.  **Install dependencies:**
    ```bash
    npm install
    ```

## Configuration

1.  Create a `.env` file in the root directory of the project.

2.  Add the following configuration to your `.env` file. Adjust the `MONGO_URI` if your MongoDB instance is running elsewhere.

    ```env
    MONGO_URI=mongodb://localhost:27017/car-park
    PORT=3000
    ```

## Running the Application

### Development Mode

To run the server with hot-reloading for development, use:

```bash
npm run dev
```

The server will start on `http://localhost:3000` and automatically restart when you make changes to the source code.

### Production Mode

To build and run the application for production:

1.  **Build the TypeScript code:**
    ```bash
    npm run build
    ```
    This command compiles the TypeScript files from `src/` into JavaScript files in the `dist/` directory.

2.  **Start the server:**
    ```bash
    npm start
    ```
    This command runs the compiled application from the `dist/` directory.

## API Endpoints

Here is a summary of the available API endpoints.

### User Routes (Base URL: `/`)

-   `GET /:card_id`: Get public information and balance for a specific card.
-   `GET /:card_id/history`: Get the transaction history for a specific card.
-   `POST /:card_id/recharge`: Recharge a card (e.g., via a payment gateway).

### Admin Routes (Base URL: `/admin`)

#### User Management
-   `POST /users`: Create a new user.

#### Card & Transaction Management
-   `POST /cards`: Register a new card and assign it to a user.
-   `DELETE /cards/:card_id`: Deactivate a card.
-   `GET /cards/:card_id/history`: Get the complete transaction history for any card.
-   `POST /cards/:card_id/recharge`: Admin-level recharge for a card (e.g., cash top-up at a counter).
-   `POST /cards/:card_id/parking`: Record a parking transaction and deduct the fee from the card's balance.


API Endpoints
Authentication (/auth)
POST /auth/register: Register a new user account.
Body: { "email": "...", "password": "...", "name": "...", "role": "user" }
POST /auth/login: Login to get a JWT token.
Body: { "email": "...", "password": "..." }
Admin Operations (/admin)
Requires Authorization: Bearer <token> header with an admin user.

User Management
GET /admin/users: List all users.
POST /admin/users: Create a new user manually.
Card Management
POST /admin/cards: Register a new RFID card and assign it to a user.
Body: { "card_id": "...", "user_id": "...", "initial_balance": 0 }
GET /admin/cards/:card_id: Get detailed information about a specific card.
POST /admin/cards/:card_id/recharge: Top up balance for a card.
Body: { "amount": 50000 }
Parking Operations
POST /admin/cards/:card_id/parking/checkin: Record a vehicle entry.
Body: { "location": "Gate A" }
POST /admin/cards/:card_id/parking/checkout: Record a vehicle exit and deduct fee.
Body: { "location": "Gate A", "fee": 10000, "checkin_time": "..." }
User Operations (/users)
Requires Authorization: Bearer <token> header.

GET /users/my-cards: Get list of cards belonging to the logged-in user.
GET /users/cards/:card_id: Get details of a specific card (must belong to user).
GET /users/cards/:card_id/history: View transaction history for a card.
Data Models
User: Stores account info (email, password, role).
Card: Links RFID card_id to a User, stores current balance and
is_active status.

Transaction: Logs all activities (RECHARGE, PARKING_FEE) with timestamps.
