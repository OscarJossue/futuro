from apps.notifications.services import send_email, send_internal_notification


def send_assignment_email(installation):
    contract = installation.contract
    tech = installation.technician
    result = send_email(
        recipient=tech.email,
        subject=f"Nueva instalación asignada {installation.number}",
        heading="Nueva instalación asignada",
        body=(
            f"Hola {tech.name}. Se te asignó la instalación {installation.number}.\n"
            f"Cliente: {contract.display_client_name}\n"
            f"Teléfono: {contract.display_client_phone}\n"
            f"Dirección: {contract.installation_address}\n"
            f"Plan: {contract.plan_name} · {contract.speed}\n"
            f"Fecha: {installation.scheduled_date.strftime('%d/%m/%Y')}\n"
            f"Hora: {installation.scheduled_time.strftime('%H:%M')}\n"
            f"Indicaciones: {installation.notes or 'Sin indicaciones adicionales.'}"
        ),
        reference=installation.number,
    )
    if result:
        send_internal_notification(f"La instalación {installation.number} fue asignada a {tech.name}.")
    return result


def send_reminder_email(installation):
    contract = installation.contract
    tech = installation.technician
    return send_email(
        recipient=tech.email,
        subject=f"Recordatorio de instalación {installation.number}",
        heading="Recordatorio de instalación para mañana",
        body=(
            f"Hola {tech.name}. Recuerda la instalación {installation.number} programada para mañana.\n"
            f"Cliente: {contract.display_client_name}\n"
            f"Teléfono: {contract.display_client_phone}\n"
            f"Dirección: {contract.installation_address}\n"
            f"Plan: {contract.plan_name} · {contract.speed}\n"
            f"Hora: {installation.scheduled_time.strftime('%H:%M')}\n"
            f"Indicaciones: {installation.notes or 'Sin indicaciones adicionales.'}"
        ),
        reference=installation.number,
    )
