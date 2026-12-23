from django.db import migrations


def repair_subcategory_schema(apps, schema_editor):
    connection = schema_editor.connection
    tables = set(connection.introspection.table_names())
    subcategory = apps.get_model("shop", "SubCategory")
    product = apps.get_model("shop", "Product")

    if subcategory._meta.db_table not in tables:
        schema_editor.create_model(subcategory)

    if product._meta.db_table not in tables:
        raise RuntimeError(
            f"Cannot repair {subcategory._meta.db_table}: "
            f"{product._meta.db_table} does not exist."
        )

    field = product._meta.get_field("product_type")
    expected_foreign_key = (
        subcategory._meta.db_table,
        field.target_field.column,
    )
    with connection.cursor() as cursor:
        constraints = connection.introspection.get_constraints(
            cursor, product._meta.db_table
        )

    column_foreign_keys = [
        constraint.get("foreign_key")
        for constraint in constraints.values()
        if constraint.get("columns") == [field.column]
        and constraint.get("foreign_key")
    ]
    if expected_foreign_key in column_foreign_keys:
        return
    if column_foreign_keys:
        raise RuntimeError(
            f"Unexpected foreign key on {product._meta.db_table}.{field.column}: "
            f"{column_foreign_keys}"
        )

    schema_editor.execute(
        schema_editor._create_fk_sql(
            product,
            field,
            "_fk_%(to_table)s_%(to_column)s",
        )
    )


class Migration(migrations.Migration):

    dependencies = [
        ("shop", "0018_rename_product_table"),
    ]

    operations = [
        migrations.RunPython(
            repair_subcategory_schema,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
