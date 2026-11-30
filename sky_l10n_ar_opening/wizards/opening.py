import base64
import math
from datetime import date, datetime
from io import BytesIO

from openpyxl import Workbook, load_workbook

from odoo import Command, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


SHEETS = {
    "Cheques de terceros": (
        "Fecha de recepción", "Cliente", "Banco emisor", "Número", "Fecha de pago",
        "Importe", "Moneda", "Diario de cartera",
    ),
    "Cheques propios": (
        "Fecha de emisión", "Proveedor", "Chequera/diario", "Número", "Fecha de pago",
        "Importe", "Debitar a banco",
    ),
}


def text(value):
    return str(value).strip() if value is not None else ""


def vat_key(value):
    return text(value).replace("-", "").replace(" ", "")


class Opening(models.TransientModel):
    _name = "sky.check.opening"
    _description = "Importar saldos iniciales de cheques"
    _check_company_auto = True

    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    opening_account_id = fields.Many2one("account.account", string="Cuenta de apertura", required=True, check_company=True)
    file = fields.Binary(string="Archivo Excel", attachment=False)
    filename = fields.Char()
    template = fields.Binary(attachment=False, readonly=True)
    template_name = fields.Char(default="saldos_cheques.xlsx")
    report = fields.Text(string="Resultado", readonly=True)
    done = fields.Boolean(readonly=True)

    def _guard(self):
        self.ensure_one()
        if not self.env.user.has_group("account.group_account_manager"):
            raise AccessError(self.env._("Solo un administrador contable puede importar saldos."))
        if self.company_id != self.env.company:
            raise UserError(self.env._("Seleccione la empresa del asistente como empresa actual."))
        if self.done:
            raise UserError(self.env._("Este archivo ya fue importado. Abra un asistente nuevo."))

    def _reopen(self):
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": self.id,
                "view_mode": "form", "target": "new"}

    def action_template(self):
        self._guard()
        book = Workbook()
        book.remove(book.active)
        for name, headers in SHEETS.items():
            sheet = book.create_sheet(name)
            sheet.append(headers)
            sheet.freeze_panes = "A2"
            for col in sheet.columns:
                sheet.column_dimensions[col[0].column_letter].width = 25
            # Identifiers are text so Excel preserves leading zeroes.
            for col in sheet.columns:
                sheet.column_dimensions[col[0].column_letter].number_format = "@"
        stream = BytesIO()
        book.save(stream)
        self.template = base64.b64encode(stream.getvalue())
        return {"type": "ir.actions.act_url", "url":
                f"/web/content/{self._name}/{self.id}/template/{self.template_name}?download=true", "target": "self"}

    def _validated_rows(self):
        self._guard()
        account = self.opening_account_id
        if (self.company_id not in account.company_ids or not account.active
                or account.account_type in ("asset_receivable", "liability_payable", "off_balance")
                or account.currency_id):
            raise UserError(self.env._("Use una cuenta de apertura activa, de esta empresa, sin moneda fija ni tipo cliente/proveedor."))
        try:
            book = load_workbook(BytesIO(base64.b64decode(self.file or b"")), data_only=False)
        except Exception as exc:
            raise UserError(self.env._("No se pudo leer el archivo XLSX.")) from exc
        # All lookups are batched, outside the row loops. Ambiguous names are rejected.
        partners = self.env["res.partner"].search([("company_id", "in", [False, self.company_id.id])])
        banks = self.env["res.bank"].search([])
        journals = self.env["account.journal"].search([("company_id", "=", self.company_id.id), ("type", "in", ["bank", "cash"])])
        currencies = self.env["res.currency"].search([])
        rates = self.env["res.currency.rate"].search([("company_id", "in", [False, self.company_id.id, self.company_id.root_id.id])])
        existing = self.env["l10n_latam.check"].search([("company_id", "=", self.company_id.id)])

        def index(records, keys):
            result = {}
            for record in records:
                for key in set(keys(record)) - {""}:
                    result.setdefault(key, records.browse())
                    result[key] |= record
            return result

        partner_index = index(partners, lambda p: [p.name, vat_key(p.vat)])
        bank_index = index(banks, lambda b: [b.name, b.bank_number])
        journal_index = index(journals, lambda j: [j.name, j.code])
        currency_index = index(currencies, lambda c: [c.name])
        own_lines = journals.outbound_payment_method_line_ids.filtered(lambda m: m.code == "own_checks" and m.payment_account_id)
        own_index = index(own_lines, lambda m: [m.name, f"{m.journal_id.code}/{m.name}"])
        seen = {(c.payment_method_code, c.payment_method_line_id.id if c.payment_method_code == "own_checks" else c.original_journal_id.id, c.bank_id.id, c.name) for c in existing}
        errors, prepared = [], []

        def resolve(mapping, key, label):
            record = mapping.get(text(key))
            if not record or len(record) != 1:
                raise ValueError(self.env._("%(label)s inexistente o ambiguo: %(key)s", label=label, key=text(key)))
            return record

        def parse_date(value):
            if isinstance(value, datetime):
                return value.date()
            if isinstance(value, date):
                return value
            try:
                return date.fromisoformat(text(value))
            except ValueError as exc:
                raise ValueError(self.env._("Use una fecha válida de Excel o AAAA-MM-DD.")) from exc

        for name, headers in SHEETS.items():
            if name not in book.sheetnames or tuple(c.value for c in book[name][1]) != headers:
                errors.append(self.env._("Hoja %s ausente o cabecera distinta de la plantilla.", name))
                continue
            for number, row in enumerate(book[name].iter_rows(min_row=2, values_only=True), 2):
                if not any(v is not None for v in row):
                    continue
                try:
                    if any(v is None or text(v) == "" for v in row):
                        raise ValueError(self.env._("Complete todas las columnas."))
                    if any(isinstance(v, str) and v.startswith("=") for v in row):
                        raise ValueError(self.env._("No se admiten fórmulas; pegue valores."))
                    own = name == "Cheques propios"
                    issued, due = parse_date(row[0]), parse_date(row[4])
                    if due < issued:
                        raise ValueError(self.env._("La fecha de pago es anterior a la recepción/emisión."))
                    partner = resolve(partner_index, vat_key(row[1]), self.env._("Tercero")) if vat_key(row[1]).isdigit() else resolve(partner_index, row[1], self.env._("Tercero"))
                    chosen_method = own_lines.browse()
                    if own and text(row[2]) not in journal_index:
                        chosen_method = resolve(own_index, row[2], self.env._("Chequera"))
                        journal = chosen_method.journal_id
                    else:
                        journal = resolve(journal_index, row[2] if own else row[7], self.env._("Diario"))
                    bank = banks.browse() if own else resolve(bank_index, row[2], self.env._("Banco"))
                    currency = (journal.currency_id or self.company_id.currency_id) if own else resolve(currency_index, row[6], self.env._("Moneda"))
                    if journal.currency_id and journal.currency_id != currency:
                        raise ValueError(self.env._("La moneda no coincide con la del diario."))
                    if currency != self.company_id.currency_id and not rates.filtered(lambda r, currency=currency, issued=issued: r.currency_id == currency and r.name <= issued):
                        raise ValueError(self.env._("Configure una cotización de la moneda a la fecha de recepción/emisión."))
                    try:
                        if isinstance(row[5], bool):
                            raise ValueError()
                        amount = float(row[5])
                    except (ValueError, TypeError) as exc:
                        raise ValueError(self.env._("El importe debe ser un número, sin símbolo monetario.")) from exc
                    if not math.isfinite(amount) or amount <= 0 or currency.is_zero(amount):
                        raise ValueError(self.env._("El importe debe ser positivo."))
                    code = "own_checks" if own else "new_third_party_checks"
                    methods = chosen_method or (journal.outbound_payment_method_line_ids if own else journal.inbound_payment_method_line_ids).filtered(lambda m, code=code: m.code == code and m.payment_account_id)
                    if len(methods) != 1 or methods.payment_account_id == account:
                        raise ValueError(self.env._("Indique una chequera única o un diario con un único método de cheques configurado; su cuenta pendiente debe ser distinta de apertura."))
                    outstanding = methods.payment_account_id
                    if not outstanding.active or (outstanding.currency_id and outstanding.currency_id != currency):
                        raise ValueError(self.env._("La cuenta pendiente está archivada o tiene moneda incompatible."))
                    if own and (journal.type != "bank" or not journal.check_add_debit_button or not methods.payment_account_id.reconcile):
                        raise ValueError(self.env._("El diario propio debe permitir débito y usar cuenta pendiente conciliable."))
                    if not own and not journal.inbound_payment_method_line_ids.filtered(lambda m: m.code == "in_third_party_checks"):
                        raise ValueError(self.env._("El diario de cartera debe permitir cheques de terceros existentes."))
                    if not own and not partner.vat:
                        raise ValueError(self.env._("El cliente debe tener CUIT para identificar al librador."))
                    debit = resolve(journal_index, row[6], self.env._("Debitar a banco")) if own else journals.browse()
                    if own and (debit.type != "bank" or not debit.default_account_id or debit.default_account_id == outstanding or (debit.currency_id and debit.currency_id != currency)):
                        raise ValueError(self.env._("El banco de débito debe tener cuenta bancaria y moneda compatible."))
                    key = (code, methods.id if own else journal.id, bank.id, text(row[3]))
                    if key in seen:
                        raise ValueError(self.env._("Cheque duplicado en el archivo o en la empresa."))
                    seen.add(key)
                    check = {"name": text(row[3]), "amount": amount, "payment_date": due}
                    if own:
                        check["sky_debit_journal_id"] = debit.id
                    else:
                        check.update(bank_id=bank.id, issuer_vat=partner.vat)
                    prepared.append((name, number, {
                        "company_id": self.company_id.id, "date": issued, "partner_id": partner.id,
                        "payment_type": "outbound" if own else "inbound", "partner_type": "supplier" if own else "customer",
                        "journal_id": journal.id, "payment_method_line_id": methods.id,
                        "currency_id": currency.id, "amount": amount, "destination_account_id": account.id,
                        "memo": self.env._("Saldo inicial de cheque %s", text(row[3])),
                        "l10n_latam_new_check_ids": [Command.create(check)],
                    }))
                except (ValueError, TypeError) as exc:
                    errors.append(self.env._("%(sheet)s, fila %(row)s: %(error)s", sheet=name, row=number, error=str(exc)))
        book.close()
        if not prepared and not errors:
            errors.append(self.env._("El archivo no contiene cheques."))
        self.report = self.env._("Filas válidas: %(valid)s. Errores: %(errors)s.", valid=len(prepared), errors=len(errors)) + "\n" + "\n".join(errors)
        return prepared, errors

    def action_validate(self):
        self._validated_rows()
        return self._reopen()

    def action_import(self):
        rows, errors = self._validated_rows()
        if errors:
            return self._reopen()
        # Native constraints may detect additional problems. Roll back the entire batch,
        # including posted moves, before reporting the offending row.
        try:
            with self.env.cr.savepoint():
                for _sheet, _number, values in rows:
                    payment = self.env["account.payment"].create(values)
                    payment.action_post()
        except (UserError, ValidationError) as exc:
            self.report = self.env._("%(sheet)s, fila %(row)s: %(error)s. No se importó ninguna fila.",
                            sheet=_sheet, row=_number, error=str(exc))
            return self._reopen()
        self.done = True
        self.report = self.env._("Importación completada: %s cheques. No vuelva a cargar este archivo.", len(rows))
        return self._reopen()
