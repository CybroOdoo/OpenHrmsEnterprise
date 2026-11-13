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
Tests for hr_document.py
Model: hr.document  (Document Template)
"""
from psycopg2 import IntegrityError

from odoo.tests.common import TransactionCase


class TestHrDocument(TransactionCase):
    """Test cases for the HrDocument model (hr.document)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.doc_template = cls.env['hr.document'].create({
            'name': 'Passport Template',
            'note': 'Keep a copy of the employee passport.',
        })

    def test_01_template_creation(self):
        """Test that a document template is created correctly."""
        self.assertTrue(self.doc_template.id,
                        "Document template should have a valid ID.")
        self.assertEqual(self.doc_template.name, 'Passport Template',
                         "Template name should match.")

    def test_02_template_note_field(self):
        """Test that the note field stores text correctly."""
        self.assertEqual(self.doc_template.note,
                         'Keep a copy of the employee passport.',
                         "Template note should match.")

    def test_03_template_name_required(self):
        """Test that creating a template without a name raises an error."""
        with self.assertRaises(IntegrityError):
            self.env['hr.document'].create({'name': False})
            self.env.flush_all()

    def test_04_template_update_note(self):
        """Test that the note on a document template can be updated."""
        self.doc_template.write({'note': 'Updated note content.'})
        self.assertEqual(self.doc_template.note, 'Updated note content.',
                         "Template note should be updated after write.")

    def test_05_multiple_templates(self):
        """Test that multiple document templates can be created."""
        license_tmpl = self.env['hr.document'].create({
            'name': 'License Template',
        })
        self.assertTrue(license_tmpl.id)
        self.assertNotEqual(license_tmpl.id, self.doc_template.id,
                            "Two templates should have different IDs.")
