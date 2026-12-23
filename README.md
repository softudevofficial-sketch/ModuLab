# myshop
MyShop E-commerce

## Pagos en línea con Wompi (Colombia)

El pago en línea funciona con el **Checkout Web de Wompi** (tarjetas débito/crédito, PSE, Nequi y Bancolombia) y eventos `transaction.updated` para confirmar el pago en el servidor. La integración vive en `ModuLab/payment/` (`wompi.py`, `views.py`, `webhooks.py`).

### Variables de entorno

Las llaves **no** van en el código: se leen de variables de entorno en `ModuLab/ModuLab/settings.py`.

| Variable | Descripción |
| --- | --- |
| `WOMPI_ENV` | `sandbox` (pruebas) o `production` (producción). Por defecto `sandbox`. |
| `WOMPI_PUBLIC_KEY` | Llave pública del comercio (`pub_test_...` / `pub_prod_...`). |
| `WOMPI_PRIVATE_KEY` | Llave privada (`prv_test_...` / `prv_prod_...`). Se usa para consultar la transacción al volver del checkout. |
| `WOMPI_INTEGRITY_SECRET` | Secreto de integridad (`test_integrity_...` / `prod_integrity_...`). Firma el monto y la referencia del checkout. |
| `WOMPI_EVENTS_SECRET` | Secreto de eventos (`test_events_...` / `prod_events_...`). Valida el checksum de los webhooks. |

En PowerShell (sesión actual):

```powershell
$env:WOMPI_ENV = "sandbox"
$env:WOMPI_PUBLIC_KEY = "pub_test_..."
$env:WOMPI_PRIVATE_KEY = "prv_test_..."
$env:WOMPI_INTEGRITY_SECRET = "test_integrity_..."
$env:WOMPI_EVENTS_SECRET = "test_events_..."
```

En el servidor de producción, define las mismas variables con las llaves `prod_*` y `WOMPI_ENV=production` (por ejemplo en el panel de variables de entorno del hosting).

### Configuración en el Dashboard de Comercios de Wompi

1. Crea/entra a tu comercio en <https://comercios.wompi.co> y copia las llaves de **Desarrollo** para probar o las de **Producción** para cobrar.
2. Registra la **URL de eventos** apuntando a `https://<tu-dominio>/payment/webhook/`. Wompi enviará el evento `transaction.updated`; el servidor valida el checksum (`X-Event-Checksum` / `signature.checksum`) y marca el pedido como pagado solo si el estado es `APPROVED`, la moneda es `COP` y el monto coincide con el total del pedido.
3. La URL de redirección se envía automáticamente en cada checkout: `https://<tu-dominio>/payment/completed/` (Wompi la devuelve con `?id=<transacción>`). Al volver, la vista consulta la transacción con la llave privada y muestra el resultado; el webhook es la confirmación definitiva.

> En local Wompi no puede llegar a `127.0.0.1`: para probar webhooks expón el servidor con un túnel (ngrok, cloudflared, etc.) y registra `https://<subdominio>/payment/webhook/` como URL de eventos. Sin túnel, el retorno del checkout sigue funcionando porque consulta la transacción directamente contra la API.
>
> Si faltan `WOMPI_PUBLIC_KEY` o `WOMPI_INTEGRITY_SECRET`, la tienda muestra un aviso de «pago en línea no disponible» y mantiene la opción de pago manual por Nequi.

### Pruebas

```powershell
python manage.py test payment
```

Los tests cubren la firma de integridad, la URL del checkout, la validación del checksum del webhook (válido, inválido y adulterado), la idempotencia de eventos `APPROVED`, montos/moneda incorrectos y el retorno del checkout.

### Migración de base de datos

La migración `orders/0007_wompi` renombra `Order.stripe_id` a `Order.wompi_id` y añade `Order.wompi_reference`:

```powershell
python manage.py migrate
```
