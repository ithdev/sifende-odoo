from odoo.exceptions import UserError
from odoo.tests import tagged

from ..services.request_builder import SifendeRequestBuilder
from .common import SifendeCommon


@tagged("post_install", "-at_install", "l10n_py_edi_sifende")
class TestPygRounding(SifendeCommon):
    def term(self, days_and_percents):
        return self.env["account.payment.term"].create(
            {
                "name": "Plan de cuotas",
                "line_ids": [
                    (
                        0,
                        0,
                        {
                            "value": "percent",
                            "value_amount": percent,
                            "delay_type": "days_after",
                            "nb_days": days,
                        },
                    )
                    for days, percent in days_and_percents
                ],
            }
        )

    def cash_rounding(self, strategy):
        return self.env["account.cash.rounding"].create(
            {
                "name": f"Redondeo a 50 {strategy}",
                "rounding": 50,
                "strategy": strategy,
                "rounding_method": "HALF-UP",
                "profit_account_id": self.account_income.id,
                "loss_account_id": self.account_income.id,
            }
        )

    def test_el_pago_de_contado_cubre_el_saldo_exacto(self):
        move = self.make_move("fe", lines=[self.line(price=107437.0)])
        self.assertEqual(move.amount_residual, 107437)
        payload = self.sent_payload(move)
        self.assertEqual(payload["redondeo"], 0)
        self.assertEqual(payload["pagos"][0]["montoPago"], move.amount_residual)

    def test_un_total_multiplo_de_50_no_cambia(self):
        move = self.make_move("fe", lines=[self.line(price=362400.0)])
        payload = self.sent_payload(move)
        self.assertEqual([p["montoPago"] for p in payload["pagos"]], [362400])

    def test_un_resto_de_49_no_se_descontara_sin_ajuste(self):
        move = self.make_move("fe", lines=[self.line(price=362449.0)])
        payload = self.sent_payload(move)
        self.assertEqual(payload["pagos"][0]["montoPago"], 362449)

    def test_las_cuotas_30_70_cubren_el_total_exacto(self):
        move = self.make_move(
            "fe",
            lines=[self.line(price=55125.0, tax=self.tax_5)],
            invoice_payment_term_id=self.term([(30, 30), (60, 70)]).id,
        )
        payload = self.sent_payload(move)
        amounts = [c["monto"] for c in payload["credito"]["detalleCuotas"]]
        self.assertEqual(amounts, [16538, 38587])
        self.assertEqual(sum(amounts), 55125)

    def test_las_cuotas_de_un_total_multiplo_de_50_siguen_iguales(self):
        move = self.make_move(
            "fe",
            lines=[self.line(price=362400.0)],
            invoice_payment_term_id=self.term([(30, 30), (60, 70)]).id,
        )
        payload = self.sent_payload(move)
        amounts = [c["monto"] for c in payload["credito"]["detalleCuotas"]]
        self.assertEqual(amounts, [108720, 253680])

    def test_el_resto_del_reparto_va_a_la_ultima_cuota(self):
        move = self.make_move(
            "fe",
            lines=[self.line(price=100099.0)],
            invoice_payment_term_id=self.term(
                [(30, 33.33), (60, 33.33), (90, 33.34)]
            ).id,
        )
        payload = self.sent_payload(move)
        amounts = [c["monto"] for c in payload["credito"]["detalleCuotas"]]
        self.assertEqual(sum(amounts), 100099)
        self.assertEqual(amounts[:2], [33363, 33363])
        self.assertEqual(amounts[2], 100099 - 33363 * 2)

    def test_varios_pagos_se_reparten_en_proporcion(self):
        builder = SifendeRequestBuilder(self.env, lambda _category, _code: "X")
        result = builder._distribute(
            [30000, 25125],
            builder._payment_total({"totalOperacion": 55125, "montoTotal": 55100}, 0),
            0,
        )
        self.assertEqual(result, [29986, 25114])
        self.assertEqual(sum(result), 55100)

    def test_otras_monedas_no_se_redondean_a_50(self):
        total = SifendeRequestBuilder._payment_total({"montoTotal": 30.75}, 2)
        self.assertEqual(str(total), "30.75")

        builder = SifendeRequestBuilder(self.env, lambda *_: "X")
        self.assertIsNone(builder._rounding({"montoTotal": 30.75}, "USD"))
        with self.assertRaisesRegex(UserError, "redondeo"):
            builder._rounding({"totalOperacion": 30.75, "montoTotal": 30}, "USD")

    def test_factura_en_dolares_paga_centavos_sin_ajuste_pyg(self):
        usd = self.env.ref("base.USD")
        usd.active = True
        move = self.make_move(
            "fe",
            lines=[self.line(price=30.75)],
            currency_id=usd.id,
            l10n_py_exchange_rate=7600,
        )
        payload = self.sent_payload(move)
        self.assertNotIn("redondeo", payload)
        self.assertEqual(payload["monedaOperacion"], "USD")
        self.assertEqual(payload["pagos"][0]["montoPago"], 30.75)
        self.assertEqual(move.amount_residual, 30.75)

    def test_el_ajuste_debe_ser_el_resto_exacto(self):
        builder = SifendeRequestBuilder(self.env, lambda *_: "X")
        with self.assertRaisesRegex(UserError, "redondeo"):
            builder._rounding({"totalOperacion": 107437, "montoTotal": 107430}, "PYG")

    def test_un_ajuste_hacia_arriba_no_se_envia(self):
        move = self.make_move(
            "fe",
            lines=[self.line(price=55125.0, tax=self.tax_5)],
            invoice_cash_rounding_id=self.cash_rounding("add_invoice_line").id,
        )
        self.assertEqual(move.amount_total, 55150)
        move.action_send_edi()
        self.assertEqual(move.l10n_py_edi_status, "error")
        self.assertIn("redondeo", move.l10n_py_edi_message)
        self.assertFalse(self.fake.calls_to("POST", "/documento-electronico$"))

    def test_el_ajuste_contable_se_declara_una_sola_vez(self):
        for strategy in ("add_invoice_line", "biggest_tax"):
            with self.subTest(strategy=strategy):
                move = self.make_move(
                    "fe",
                    lines=[self.line(price=55124.0, tax=self.tax_5)],
                    invoice_cash_rounding_id=self.cash_rounding(strategy).id,
                )
                self.assertEqual(move.amount_total, 55100)
                payload = self.sent_payload(move)
                self.assertEqual(len(payload["items"]), 1)
                self.assertEqual(payload["redondeo"], 24)
                self.assertEqual(payload["pagos"][0]["montoPago"], 55100)

    def test_las_cuotas_con_redondeo_de_efectivo_cubren_el_total_de_sifende(self):
        move = self.make_move(
            "fe",
            lines=[self.line(price=55124.0, tax=self.tax_5)],
            invoice_cash_rounding_id=self.cash_rounding("add_invoice_line").id,
            invoice_payment_term_id=self.term([(30, 30), (60, 70)]).id,
        )
        payload = self.sent_payload(move)
        amounts = [c["monto"] for c in payload["credito"]["detalleCuotas"]]
        self.assertEqual(payload["redondeo"], 24)
        self.assertEqual(sum(amounts), 55100)
        self.assertEqual(len(amounts), 2)
