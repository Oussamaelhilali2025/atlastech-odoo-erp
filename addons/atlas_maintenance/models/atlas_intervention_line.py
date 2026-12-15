from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AtlasInterventionLine(models.Model):
    _name = "atlas.intervention.line"
    _description = "Pièce utilisée sur une intervention"
    _order = "id"

    intervention_id = fields.Many2one(
        "atlas.intervention",
        "Intervention",
        required=True,
        ondelete="cascade",
        index=True,
    )
    product_id = fields.Many2one(
        "product.product",
        "Pièce",
        required=True,
        domain=[("type", "=", "consu"), ("is_storable", "=", True)],
    )
    name = fields.Char("Désignation", related="product_id.name", readonly=True)
    uom_id = fields.Many2one("uom.uom", "Unité", related="product_id.uom_id")
    quantity = fields.Float("Quantité", default=1.0, required=True)
    price_unit = fields.Float("Coût unitaire (MAD)", default=0.0)
    subtotal = fields.Monetary(
        "Sous-total",
        compute="_compute_subtotal",
        store=True,
        currency_field="currency_id",
    )
    currency_id = fields.Many2one(related="intervention_id.currency_id")
    company_id = fields.Many2one(related="intervention_id.company_id")

    @api.depends("quantity", "price_unit")
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.price_unit

    @api.onchange("product_id")
    def _onchange_product_id(self):
        if self.product_id:
            self.price_unit = self.product_id.standard_price
            if not self.quantity:
                self.quantity = 1.0

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            product_id = vals.get("product_id")
            if product_id and "price_unit" not in vals:
                product = self.env["product.product"].browse(product_id)
                vals["price_unit"] = product.standard_price
        return super().create(vals_list)

    @api.constrains("quantity")
    def _check_quantity(self):
        for line in self:
            if line.quantity <= 0:
                raise ValidationError(
                    "La quantité de la pièce doit être strictement positive."
                )

    @api.constrains("product_id")
    def _check_product_type(self):
        for line in self:
            if line.product_id and (
                line.product_id.type != "consu" or not line.product_id.is_storable
            ):
                raise ValidationError(
                    "Seuls les produits stockables peuvent être utilisés comme "
                    "pièces sur une intervention."
                )
