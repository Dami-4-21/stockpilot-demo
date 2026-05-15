from app.db import get_db
from app.exceptions import AppError


class CatalogService:
    @staticmethod
    def list_categories():
        db = get_db()
        return [
            dict(row)
            for row in db.execute(
                """
                SELECT id, name
                FROM categories
                WHERE is_active = 1
                ORDER BY name
                """
            ).fetchall()
        ]

    @staticmethod
    def create_category(name, actor_user_id):
        db = get_db()
        try:
            cursor = db.execute(
                """
                INSERT INTO categories (name, is_active, created_by, updated_by)
                VALUES (?, 1, ?, ?)
                """,
                (name, actor_user_id, actor_user_id),
            )
            db.commit()
        except Exception as exc:
            raise AppError("A category with that name already exists.", 409) from exc
        return cursor.lastrowid

    @staticmethod
    def list_products(query="", category_id=None, include_inactive=False):
        db = get_db()
        conditions = []
        params = []

        if query:
            conditions.append("(p.name LIKE ? OR p.sku LIKE ?)")
            params.extend([f"%{query}%", f"%{query}%"])
        if category_id:
            conditions.append("p.category_id = ?")
            params.append(category_id)
        if not include_inactive:
            conditions.append("p.is_active = 1")

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = db.execute(
            f"""
            SELECT
                p.id,
                p.sku,
                p.name,
                p.description,
                p.price,
                p.low_stock_threshold,
                p.category_id,
                p.is_active,
                p.created_at,
                p.updated_at,
                c.name AS category_name,
                COALESCE(s.quantity, 0) AS current_stock,
                (
                    SELECT created_at
                    FROM stock_movements sm
                    WHERE sm.product_id = p.id
                    ORDER BY sm.created_at DESC
                    LIMIT 1
                ) AS last_movement_at
            FROM products p
            LEFT JOIN categories c ON c.id = p.category_id
            LEFT JOIN stock_levels s ON s.product_id = p.id
            {where_clause}
            ORDER BY p.name
            """,
            params,
        ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get_product(product_id):
        db = get_db()
        row = db.execute(
            """
            SELECT
                p.id,
                p.sku,
                p.name,
                p.description,
                p.price,
                p.low_stock_threshold,
                p.category_id,
                p.is_active,
                c.name AS category_name,
                COALESCE(s.quantity, 0) AS current_stock
            FROM products p
            LEFT JOIN categories c ON c.id = p.category_id
            LEFT JOIN stock_levels s ON s.product_id = p.id
            WHERE p.id = ?
            """,
            (product_id,),
        ).fetchone()
        if not row:
            raise AppError("Product not found.", 404)
        return dict(row)

    @staticmethod
    def save_product(product_id, data, actor_user_id):
        db = get_db()
        try:
            if product_id:
                cursor = db.execute(
                    """
                    UPDATE products
                    SET sku = ?, name = ?, description = ?, price = ?, low_stock_threshold = ?,
                        category_id = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ? AND is_active = 1
                    """,
                    (
                        data["sku"],
                        data["name"],
                        data["description"],
                        data["price"],
                        data["low_stock_threshold"],
                        data["category_id"],
                        actor_user_id,
                        product_id,
                    ),
                )
                if cursor.rowcount == 0:
                    raise AppError("Product not found.", 404)
                db.commit()
                return product_id

            cursor = db.execute(
                """
                INSERT INTO products (
                    sku, name, description, price, low_stock_threshold,
                    category_id, is_active, created_by, updated_by
                )
                VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (
                    data["sku"],
                    data["name"],
                    data["description"],
                    data["price"],
                    data["low_stock_threshold"],
                    data["category_id"],
                    actor_user_id,
                    actor_user_id,
                ),
            )
            db.execute(
                "INSERT INTO stock_levels (product_id, quantity, updated_at) VALUES (?, 0, CURRENT_TIMESTAMP)",
                (cursor.lastrowid,),
            )
            db.commit()
            return cursor.lastrowid
        except AppError:
            raise
        except Exception as exc:
            raise AppError("Could not save product. Check SKU uniqueness and category.", 409) from exc

    @staticmethod
    def archive_product(product_id, actor_user_id):
        db = get_db()
        cursor = db.execute(
            """
            UPDATE products
            SET is_active = 0, updated_by = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND is_active = 1
            """,
            (actor_user_id, product_id),
        )
        if cursor.rowcount == 0:
            raise AppError("Product not found.", 404)
        db.commit()
