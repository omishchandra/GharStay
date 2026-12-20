"""
seed.py - Adds realistic sample data so GharStay looks alive on first run.

Demo accounts created automatically when the database is empty:
  - Host:  anita@gharstay.demo   /  password123
  - Host:  ravi@gharstay.demo    /  password123
  - Guest: priya@gharstay.demo   /  password123
"""

from auth import hash_password
from database import get_connection, init_db


def seed_if_empty() -> None:
    """Insert demo users, homestay listings, bookings, and reviews if DB is empty."""
    init_db()
    conn = get_connection()
    try:
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count > 0:
            return

        # 1. Demo users
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ("Anita Sharma", "anita@gharstay.demo", hash_password("password123"), "host"),
        )
        anita_id = cur.lastrowid

        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ("Ravi Nair", "ravi@gharstay.demo", hash_password("password123"), "host"),
        )
        ravi_id = cur.lastrowid

        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ("Priya Mehta", "priya@gharstay.demo", hash_password("password123"), "guest"),
        )
        priya_id = cur.lastrowid

        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ("Kabir Joshi", "kabir@gharstay.demo", hash_password("password123"), "guest"),
        )
        kabir_id = cur.lastrowid

        # 2. Sample homestay listings across Indian cities
        listings_data = [
            (
                anita_id,
                "Sunny Courtyard Room near Hawa Mahal",
                "Jaipur",
                1400,
                "veg",
                "Hindi, English, Rajasthani",
                "Stay with our family in a quiet lane 10 minutes from the Pink City bazaars. Includes a bright private room with attached bathroom, morning chai on the terrace, and home-cooked dal baati or seasonal Rajasthani thalis.",
                "Private room, Attached bathroom, Home-cooked veg meals, Terrace chai",
            ),
            (
                anita_id,
                "Peaceful Jain Family Home in C-Scheme",
                "Jaipur",
                1650,
                "jain",
                "Hindi, English, Gujarati",
                "A calm, spotless family home ideal for solo travellers and couples. We cook fresh pure Jain meals (no onion, no garlic) for breakfast and dinner. High-speed Wi-Fi and a small study desk inside your room.",
                "Private room, Attached bathroom, Pure Jain meals, Fast Wi-Fi",
            ),
            (
                ravi_id,
                "Backwater Breeze Guest Room",
                "Kochi",
                1550,
                "non-veg",
                "Malayalam, English, Hindi",
                "Wake up to birds and coconut palms in Fort Kochi. Enjoy appam and stew or fresh Kerala fish curry prepared in our family kitchen. Dedicated room with private entry and attached modern bath.",
                "Private room, Attached bathroom, Kerala home-cooked meals, Private entry",
            ),
            (
                ravi_id,
                "Garden Terrace Stay in Indiranagar",
                "Bengaluru",
                1900,
                "veg",
                "Kannada, English, Hindi, Tamil",
                "Warm South Indian household tucked inside a leafy street. Great for short work trips or weekend visits. Filter coffee every morning, homemade idli/dosa breakfast, and peaceful dinner with the family.",
                "Private room, Attached bathroom, South Indian meals, Work desk & Wi-Fi",
            ),
            (
                anita_id,
                "Lakeview Verandah Room in Old City",
                "Udaipur",
                1800,
                "veg",
                "Hindi, English, Marwari",
                "Minutes from Lake Pichola, our family welcomes guests into a breezy upper-floor room with colorful block-print textiles, attached bathroom, and fresh home-cooked Mewari meals.",
                "Private room, Attached bathroom, Rooftop lake view, Home-cooked meals",
            ),
            (
                ravi_id,
                "Quiet Heritage Home near Deccan",
                "Pune",
                1250,
                "jain",
                "Marathi, Hindi, English",
                "Clean, welcoming Maharashtrian family home near cafes and colleges. We happily prepare fresh Jain or satvik vegetarian dinners and poha/upma for breakfast. Safe neighborhood and flexible check-in.",
                "Private room, Attached bathroom, Jain/Satvik meals, Safe residential lane",
            ),
            (
                ravi_id,
                "Coastal Spice Kitchen Homestay",
                "Kochi",
                1750,
                "veg",
                "Malayalam, English, Tamil",
                "A relaxed vegetarian family stay near the ferry jetty. Learn a quick Kerala recipe with Amma in the evening, and enjoy quiet nights in your private room with attached bath and AC.",
                "Private room, Attached bathroom, AC, Veg Kerala meals",
            ),
            (
                anita_id,
                "Old Town Family Room near Ghats",
                "Varanasi",
                1300,
                "veg",
                "Hindi, English, Bengali",
                "A comforting sanctuary a short walk from Assi Ghat. Our family serves freshly cooked home meals and guides you to the best sunrise boat rides and quiet temples.",
                "Private room, Attached bathroom, Satvik home meals, Local guidance",
            ),
        ]

        listing_ids = []
        for row in listings_data:
            cur = conn.execute(
                """
                INSERT INTO listings
                    (host_id, title, city, price_per_night, food_type, languages, description, amenities)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                row,
            )
            listing_ids.append(cur.lastrowid)

        # 3. Sample bookings (one already reviewed, one accepted & ready to review, one pending)
        # Accepted + reviewed booking on Jaipur Courtyard
        cur = conn.execute(
            """
            INSERT INTO bookings
                (listing_id, guest_id, check_in, check_out, guests_count, total_price, guest_note, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (listing_ids[0], priya_id, "2026-12-28", "2026-12-30", 1, 2800, "Arriving by morning train!", "accepted"),
        )
        booking_1_id = cur.lastrowid

        # Accepted (not yet reviewed) booking on Kochi Backwater so Priya can test leaving a review
        conn.execute(
            """
            INSERT INTO bookings
                (listing_id, guest_id, check_in, check_out, guests_count, total_price, guest_note, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (listing_ids[2], priya_id, "2027-01-05", "2027-01-07", 2, 3100, "Excited to try home-cooked Kerala food!", "accepted"),
        )

        # Pending booking request for Anita to accept or decline in Host Dashboard
        conn.execute(
            """
            INSERT INTO bookings
                (listing_id, guest_id, check_in, check_out, guests_count, total_price, guest_note, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (listing_ids[1], kabir_id, "2027-01-12", "2027-01-15", 1, 4950, "Visiting Jaipur for a friend's wedding.", "pending"),
        )

        # Conflicting pending request on Jaipur Courtyard (demonstrates overlap warning!)
        conn.execute(
            """
            INSERT INTO bookings
                (listing_id, guest_id, check_in, check_out, guests_count, total_price, guest_note, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (listing_ids[0], kabir_id, "2026-12-29", "2026-12-31", 1, 2800, "Hoping these dates are free!", "pending"),
        )

        # 4. Sample reviews so ratings display right away
        conn.execute(
            """
            INSERT INTO reviews (booking_id, listing_id, guest_id, rating, comment)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                booking_1_id,
                listing_ids[0],
                priya_id,
                5,
                "Felt just like visiting family! The room was spotless, the attached bathroom was modern, and Anita aunty's dal baati was unforgettable.",
            ),
        )

        # Extra accepted booking + review for Kochi and Bengaluru by Kabir
        cur = conn.execute(
            """
            INSERT INTO bookings
                (listing_id, guest_id, check_in, check_out, guests_count, total_price, guest_note, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (listing_ids[3], kabir_id, "2026-12-01", "2026-12-03", 1, 3800, "Working remotely for two days.", "accepted"),
        )
        booking_bengaluru_id = cur.lastrowid
        conn.execute(
            """
            INSERT INTO reviews (booking_id, listing_id, guest_id, rating, comment)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                booking_bengaluru_id,
                listing_ids[3],
                kabir_id,
                5,
                "Super fast Wi-Fi, peaceful street, and the morning filter coffee with hot dosas made my work trip a joy.",
            ),
        )

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    seed_if_empty()
    print("GharStay database initialized and seeded (if it was empty).")
