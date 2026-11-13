# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies (<https://www.cybrosys.com>).
#    Author: Cybrosys Techno Solutions (<https://www.cybrosys.com>)
#
#    This program is under the terms of the Odoo Proprietary License v1.0
#    (OPL-1). It is forbidden to publish, distribute, sublicense, or sell
#    copies of the Software or modified copies of the Software.
#
#    The above copyright notice and this permission notice must be included in
#    all copies or substantial portions of the Software.
#
#############################################################################

"""
Tests for ir_attachment.py
Model: ir.attachment  (extended with doc_attach_rel_ids and attach_rel_ids)
"""
import base64

from odoo.tests.common import TransactionCase


class TestIrAttachment(TransactionCase):
    """Test cases for the IrAttachment model extension (ir.attachment)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Create a simple ir.attachment to test the extended fields
        cls.attachment = cls.env['ir.attachment'].create({
            'name': 'test_document.pdf',
            'type': 'binary',
            'datas': base64.b64encode(b'test content'),
        })
        cls.doc_template = cls.env['hr.document'].create({
            'name': 'Template For Attachment Test',
        })

    def test_01_attachment_created(self):
        """Test that an ir.attachment can be created successfully."""
        self.assertTrue(self.attachment.id,
                        "Attachment should have a valid ID.")
        self.assertEqual(self.attachment.name, 'test_document.pdf')

    def test_02_attach_rel_ids_field_exists(self):
        """Test that the custom field attach_rel_ids exists on the model."""
        self.assertIn('attach_rel_ids',
                      self.env['ir.attachment']._fields,
                      "Field 'attach_rel_ids' should exist on ir.attachment.")

    def test_03_doc_attach_rel_ids_field_exists(self):
        """Test that the custom field doc_attach_rel_ids exists on the model."""
        self.assertIn('doc_attach_rel_ids',
                      self.env['ir.attachment']._fields,
                      "Field 'doc_attach_rel_ids' should exist on ir.attachment.")

    def test_04_link_attachment_to_document_template(self):
        """Test linking an attachment to an hr.document template via attach_rel_ids."""
        self.doc_template.write({'attach_ids': [(4, self.attachment.id)]})
        self.assertIn(self.attachment, self.doc_template.attach_ids,
                      "Attachment should be linked to the document template.")

    def test_05_attachment_type_binary(self):
        """Test that attachment type is set correctly to binary."""
        self.assertEqual(self.attachment.type, 'binary',
                         "Attachment type should be 'binary'.")
