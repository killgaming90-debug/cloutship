# CloutShip - India's Fastest Dropshipping Platform

A complete dropshipping platform connecting Creators (resellers) with Vendors (suppliers) for the Indian market.

## Features

### Public Landing Page
- Modern, responsive design
- Feature highlights
- How it works section
- Pricing comparison
- Testimonials
- FAQ section

### Creator Dashboard
- Product marketplace with 10,000+ products
- One-click product import
- Order management
- Wallet system
- Shipment tracking
- Analytics
- 14 menu items including RTO Intelligence, NDR management

### Vendor Dashboard
- Product upload and management
- Order fulfillment
- Payout tracking
- Inventory management
- 10 menu items

### Admin Panel
- User management (approve/block)
- Product approvals
- Order monitoring
- Payout processing
- Platform analytics
- Settings management
- Audit logs

## Tech Stack

- **Backend**: Python Flask
- **Database**: SQLite (auto-creates on first run)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Icons**: SVG (no emojis)
- **Fonts**: Inter (Google Fonts)

## Installation

1. Clone or download the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
python app.py
```

4. Open your browser and navigate to `http://localhost:5000`

## Default Login Credentials

| Role | Email | Password |
|------|-------|----------|
| Creator | manish@cloutship.com | Reseller@123 |
| Vendor | abctools@vendor.com | Vendor@123 |
| Admin | admin@cloutship.com | Admin@123 |

## Database

The application uses SQLite which auto-creates the database file (`cloutship.db`) on first run. No additional database setup is required.

## Project Structure

```
CloutShip/
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── cloutship.db          # SQLite database (auto-created)
├── static/
│   ├── css/
│   │   ├── style.css     # Main styles
│   │   └── dashboard.css # Dashboard styles
│   ├── js/
│   │   └── app.js        # JavaScript functionality
│   ├── images/           # Image assets
│   └── icons/            # Icon assets
└── templates/
    ├── base.html         # Base template
    ├── index.html        # Landing page
    ├── login.html        # Login page
    ├── signup.html       # Signup page
    ├── dashboard_base.html # Dashboard base
    ├── errors/           # Error pages
    ├── creator/          # Creator dashboard pages
    ├── vendor/           # Vendor dashboard pages
    └── admin/            # Admin panel pages
```

## Responsive Design

The platform is fully responsive and works on:
- Desktop (1280px+)
- Tablet (768px - 1024px)
- Mobile (< 768px)

## Platform Pricing

- **Creator**: Free to start (0% commission)
- **Vendor**: 5% commission per transaction
- **No hidden fees or monthly charges**

## API Endpoints

The application includes RESTful API endpoints for:
- User management
- Product CRUD operations
- Order processing
- Wallet transactions
- Notifications
- Admin operations

## Security Features

- Password hashing (SHA-256)
- Session management
- Role-based access control
- CSRF protection on forms

## Support

For support, contact: support@cloutship.com

## License

© 2026 CloutShip. All rights reserved. Made in India.
