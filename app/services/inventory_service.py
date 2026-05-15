from app.db import get_db
from app.exceptions import AppError
from app.services.audit_service import AuditService


class InventoryService:
    ALLOWED_MOVEMENT_TYPES = {"IN", "OUT", "ADJUSTMENT"}

    @staticmethod
    def dashboard():
        db = get_db()
        stats = db.execute(
            """
            SELECT
                COUNT(*) AS total_products,
                SUM(CASE WHEN COALESCE(s.quantity, 0) <= p.low_stock_threshold THEN 1 ELSE 0 END) AS low_stock_count
            FROM products p
            LEFT JOIN stock_levels s ON s.product_id = p.id
            WHERE p.is_active = 1
            """
        ).fetchone()
        today = db.execute(
            """
            SELECT
                SUM(CASE WHEN movement_type = 'IN' THEN quantity ELSE 0 END) AS inbound,
                SUM(CASE WHEN movement_type = 'OUT' THEN quantity ELSE 0 END) AS outbound
            FROM stock_movements
            WHERE DATE(created_at) = DATE('now')
              AND is_active = 1
            """
        ).fetchone()
        recent_movements = [
            dict(row)
            for row in db.execute(
                """
                SELECT
                    sm.id,
                    sm.movement_type,
                    sm.quantity,
                    sm.previous_stock,
                    sm.resulting_stock,
                    sm.reason,
                    sm.created_at,
                    p.name AS product_name,
                    p.sku,
                    u.full_name AS created_by_name
                FROM stock_movements sm
                JOIN products p ON p.id = sm.product_id
                JOIN users u ON u.id = sm.created_by
                WHERE sm.is_active = 1
                ORDER BY sm.created_at DESC
                LIMIT 8
                """
            ).fetchall()
        ]
        return {
            "total_products": stats["total_products"] or 0,
            "low_stock_count": stats["low_stock_count"] or 0,
            "today_inbound": today["inbound"] or 0,
            "today_outbound": today["outbound"] or 0,
            "recent_movements": recent_movements,
        }

    @staticmethod
    def inventory(query="", low_stock_only=False):
        db = get_db()
        conditions = ["p.is_active = 1"]
        params = []

        if query:
            conditions.append("(p.name LIKE ? OR p.sku LIKE ?)")
            params.extend([f"%{query}%", f"%{query}%"])
        if low_stock_only:
            conditions.append("COALESCE(s.quantity, 0) <= p.low_stock_threshold")

        rows = db.execute(
            f"""
            SELECT
                p.id,
                p.sku,
                p.name,
                p.low_stock_threshold,
                c.name AS category_name,
                COALESCE(s.quantity, 0) AS current_stock,
                CASE WHEN COALESCE(s.quantity, 0) <= p.low_stock_threshold THEN 1 ELSE 0 END AS is_low_stock,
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
            WHERE {' AND '.join(conditions)}
            ORDER BY p.name
            """,
            params,
        ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def movements(filters=None):
        filters = filters or {}
        db = get_db()
        conditions = ["sm.is_active = 1"]
        params = []

        if filters.get("query"):
            conditions.append("(p.name LIKE ? OR p.sku LIKE ? OR u.full_name LIKE ?)")
            query = f"%{filters['query']}%"
            params.extend([query, query, query])
        if filters.get("movement_type"):
            conditions.append("sm.movement_type = ?")
            params.append(filters["movement_type"])

        rows = db.execute(
            f"""
            SELECT
                sm.id,
                sm.product_id,
                sm.movement_type,
                sm.quantity,
                sm.previous_stock,
                sm.resulting_stock,
                sm.reason,
                sm.created_at,
                p.name AS product_name,
                p.sku,
                u.full_name AS created_by_name
            FROM stock_movements sm
            JOIN products p ON p.id = sm.product_id
            JOIN users u ON u.id = sm.created_by
            WHERE {' AND '.join(conditions)}
            ORDER BY sm.created_at DESC
            LIMIT 200
            """,
            params,
        ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def create_movement(product_id, movement_type, quantity, reason, created_by, idempotency_key):
        if movement_type not in InventoryService.ALLOWED_MOVEMENT_TYPES:
            raise AppError("Unsupported movement type.", 400)
        if quantity <= 0:
            raise AppError("Quantity must be greater than zero.", 400)
        if not idempotency_key:
            raise AppError("Movement request is missing a submission key.", 400)

        db = get_db()

        existing = db.execute(
            """
            SELECT id, resulting_stock
            FROM stock_movements
            WHERE idempotency_key = ?
            """,
            (idempotency_key,),
        ).fetchone()
        if existing:
            return {
                "movement_id": existing["id"],
                "resulting_stock": existing["resulting_stock"],
                "duplicate": True,
            }

        db.execute("BEGIN IMMEDIATE")
        try:
            stock_row = db.execute(
                """
                SELECT
                    p.id,
                    p.name,
                    p.is_active,
                    COALESCE(s.quantity, 0) AS current_stock
                FROM products p
                LEFT JOIN stock_levels s ON s.product_id = p.id
                WHERE p.id = ?
                """,
                (product_id,),
            ).fetchone()

            if not stock_row or not stock_row["is_active"]:
                raise AppError("Product not found.", 404)

            previous_stock = stock_row["current_stock"]
            if movement_type == "IN":
                resulting_stock = previous_stock + quantity
            elif movement_type == "OUT":
                resulting_stock = previous_stock - quantity
            else:
                resulting_stock = quantity

            if resulting_stock < 0:
                raise AppError("This movement would result in negative stock.", 400)

            cursor = db.execute(
                """
                INSERT INTO stock_movements (
                    product_id,
                    movement_type,
                    quantity,
                    previous_stock,
                    resulting_stock,
                    reason,
                    created_by,
                    idempotency_key,
                    is_active
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    product_id,
                    movement_type,
                    quantity,
                    previous_stock,
                    resulting_stock,
                    reason,
                    created_by,
                    idempotency_key,
                ),
            )
            db.execute(
                """
                INSERT INTO stock_levels (product_id, quantity, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(product_id)
                DO UPDATE SET quantity = excluded.quantity, updated_at = CURRENT_TIMESTAMP
                """,
                (product_id, resulting_stock),
            )
            AuditService.log(
                action="inventory_movement_created",
                target_type="stock_movement",
                target_id=cursor.lastrowid,
                actor_user_id=created_by,
                details={
                    "product_id": product_id,
                    "movement_type": movement_type,
                    "quantity": quantity,
                    "previous_stock": previous_stock,
                    "resulting_stock": resulting_stock,
                },
            )
            db.commit()
            return {
                "movement_id": cursor.lastrowid,
                "resulting_stock": resulting_stock,
                "duplicate": False,
            }
        except Exception:
            db.rollback()
            raise
