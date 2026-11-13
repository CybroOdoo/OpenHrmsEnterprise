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
Tests for document_type.py
Model: document.type
"""
from psycopg2 import IntegrityError

from odoo.tests.common import TransactionCase


class TestDocumentType(TransactionCase):
    """Test cases for the DocumentType model (document.type)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Create two document types for testing
        cls.doc_type_passport = cls.env['document.type'].create({
            'name': 'Passport',
        })
        cls.doc_type_license = cls.env['document.type'].create({
            'name': 'Driving License',
        })

    def test_01_document_type_create(self):
        """Test that a document type can be created with the correct name."""
        self.assertTrue(self.doc_type_passport.id,
                        "Document type 'Passport' should have a valid ID.")
        self.assertEqual(self.doc_type_passport.name, 'Passport',
                         "Document type name should be 'Passport'.")

    def test_02_document_type_name_required(self):
        """Test that creating a document type without a name raises an error."""
        with self.assertRaises(IntegrityError):
            self.env['document.type'].create({'name': False})
            self.env.flush_all()

    def test_03_multiple_document_types(self):
        """Test that two document types created in setUpClass are distinct records."""
        self.assertTrue(self.doc_type_passport.id,
                        "'Passport' type should have a valid ID.")
        self.assertTrue(self.doc_type_license.id,
                        "'Driving License' type should have a valid ID.")
        self.assertNotEqual(self.doc_type_passport.id, self.doc_type_license.id,
                            "Two document types must have different IDs.")

    def test_04_document_type_name_update(self):
        """Test that the name of a document type can be updated."""
        self.doc_type_license.write({'name': 'Driver License Updated'})
        self.assertEqual(self.doc_type_license.name, 'Driver License Updated',
                         "Document type name should be updated.")
