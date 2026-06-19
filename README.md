# Purchase Order Creator

Sistema web para gestión de órdenes de compra y materiales.

## Features

- Alta de materiales
- Importación masiva de materiales
- Creación de Purchase Orders
- Edición de Purchase Orders
- Validación automática de proveedores
- Visualización de materiales
- Visualización de órdenes de compra

## Tech Stack

- Python
- Flask
- SQLAlchemy
- WTForms
- JavaScript ES6 Modules
- Bootstrap

## Screenshots

(imágenes)

## Installation

(instrucciones)

## Database Structure

(diagrama o explicación)

## Business Rules

- Una PO solo puede contener materiales del mismo proveedor.
- El proveedor se determina automáticamente por el primer part number.
- Los materiales deben existir en el maestro de materiales.

## Future Improvements

- Recepción de materiales
- BOM Management
- Demand Planning
- Audit Trail
- User Management

## Lessons Learned

- Dynamic forms using WTForms.
- Event delegation in JavaScript.
- Client and server-side validation.
- Modular JavaScript architecture.
