# HOTEL RESERVATION AND OPERATION SYSTEM

#### Video Demo: https://www.youtube.com/watch?v=D4jOnE2hOIA

## System Description:

### Intro
This is a flask based web application that allows a small hotel to take reservations online, allocate and book rooms, handle a customer database, calculate and record payments. It was built for the final project of CS50X 2024. The application has a staff-only area, that allows the hotel to complete common administrative tasks and run the hotel, such as check in and check outs. 

### Front End
#### Website
Initially, users are greeted with a website displaying desciptions and images of the (fictional) hotel. The index page displays the live temperature in Hong Kong (location of the hotel) to the user. Other pages give details of the hotel and the rooms available. 

#### User Registration
Users are able to register for an account, which will allow them to make and cancel reservations for the hotel. There is both client side and server side validation of user inputs to ensure valid data is given in the correct format. The passwords are hashed and these hash values are stored in the user database. 

#### User Login
Users can login using thier email and password. Once the form is submitted, any stored session cookies are cleared. The password data they input is hashed dynamically and compared against the stored hash value. If the input email and password (hashed) match those stored in the users table, a session cookie is stored on the users browser and they are logged into the system. The session cookie idetifies them as a customer and not staff member. This session cookie is required to access the reservations page and to recall existing reservations. 

#### User account management
Users can access thier account management page, which displays any reservations they have made. On this page, they also have the ability to cancel these reservations using an action button. This pulls data from the reservations table and deletes it if they cancel reservations. 

#### Make a reservation
Users can check availability and make reservations. The user input is validated client sife using javascript to make sure they select a date either today or in the future for check-in and that thier check-out date is after the selected check-in date. The system then checks the reservations and rooms tables to ensure that one of the selected types of room is available over the selected dates. Unknown to the user, it also allocates the individual room. This is shown to the admin user but not to the customer as is customary for hotel bookings. The user is then passed onto the reservation confirmation page.

#### Reservation confirmation
The total price of the users stay is displayed to them on the reservation confirmation page. This calculates the price of thier room (based on the prices table) and the nights stay. It also adds a tourist tax onto the cost of the stay which is calculated separately. At this point, the user can confirm the reservation or exit the process. If they confirm the reservation is confirmed and entered into the reservations table. The user is then redirected to the Manage Account area of the website, where the reservation will show up along with all the other reservations for the user. 

#### Logout
The user can log out at any time by selecting it in the drop down menu found on every page. When clicked, the session cookies on the user's browser are cleared and the user is logged out. 

#### Admin users - login
The admin user login is the only area of the web app that is not linked from anywhere. This is to ensure that customer users do not accidently find it. The admin users would be aware of the address to find the login. Likewise, admin users are manually input into the user database, rather than registered online as this is not a required functionality. Adding this option in increases vulnerability of the web app to malicious actors. 

#### Admin users - dashboard
Admin users are presented with a dashboard upon login. This shows the list of customers that are checking-in and checking-out today, to allow fast reference at a reception desk. There is a navigation bar on the left side of the screen, with links to the available admin areas of the web app. The dashboard interrogates the reservations table to find any reservations that are due to start today (check-in) or finish today (check-out).

#### Admin users - Live Occupancy
Admin users can see the live occupancy of the hotel. This page interrogates the reservations database to find reservations that fall on todays date. 

#### Admin users - Reservations
Admin users can see all reservations in the future on this page. This data is pulled from the reservations database.

#### Admin users - Customers
Admin users can see all registered customers on this page, along with thier email address. This data is pulled from the users database.

#### Admin users - Billing page - general
Admin users are presented with a list of reservations on this page. Next to each reservation, there is an action button that takes them to the relevant reservation to view the invoice in more detail. 

#### Admin users - Billing page - detailed
Admin users are presented with these dynamically created pages which pulls the reservation data, customer data and pricing data to create an accurate invoice for each customer. The system will see if the reservation is marked as paid on the reservations table. If not, there is an action button to allow the admin user to mark the reservation as paid. This updates the reservation table and creates a new, linked entry on the transactions page. If it is already paid, the button is replaced with the text "Reservation paid". This is to allow the hotel to use a different payment processor and simply manage the outstanding payments. 

#### Admin users - Payments
Admin users can see a table showing all historic payments made to the hotel. This data is pulled from the transactions database. 

#### Admin users - Set rates
Admin users can see and modify the nightly rates for each type of room available and modify the tourist tax rate. This data is pulled from the prices table which the user can modify here. This data is then used to quote rates for reservations and for generating invoices. 

#### Credits page
Linked from every page on the website, the credits page lists the various systems, tools and software used to create this web app. It also lists the sources of the imagery used on the website to make the fictional hotel more realistic. 

### Back End
#### Introduction
The back end of this web app is created in Flask, using the Jinja templating engine. HTML, CSS and Javascript are used for page generation. The database system used is SQLite3. 

### Database structure
#### Prices Table: Stores pricing information.
    id: Unique identifier for each price entry.
    type: Type of price (e.g., room type).
    price: The actual price.

#### Rooms Table: Keeps track of room details.
    room_id: Unique identifier for each room.
    number: Room number.
    type: Type of room.

#### Users Table: Contains user information.
    id: Unique identifier for each user.
    username: User's unique username.
    hash: Password hash for security.
    user_class: User's classification or role.
    surname: User's last name.
    first_name: User's first name.

#### Reservations Table: Manages room reservations.
    reservation_id: Unique identifier for each reservation.
    user_id: ID of the user who made the reservation.
    room_id: ID of the reserved room.
    check_in_date: Check-in date for the reservation.
    check_out_date: Check-out date for the reservation.
    occupied: Status indicating if the room is occupied.
    paid: Status indicating if the reservation is paid.

#### Transactions Table: Records financial transactions.
    transaction_id: Unique identifier for each transaction.
    user_id: ID of the user involved in the transaction.
    timestamp: Date and time of the transaction.
    amount: Amount of money involved in the transaction.

#### Reservations Table Relationships:
    Links to the Users table via user_id.
    Links to the Rooms table via room_id.
#### Transactions Table Relationships:
    Links to the Users table via user_id.
