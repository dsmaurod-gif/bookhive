package bookhive

import rego.v1

# RNF-15: el Auto Scaling no puede superar 10 instancias en total
deny contains msg if {
	some rc in input.resource_changes
	rc.type == "aws_autoscaling_group"
	rc.change.after.max_size > 10
	msg := sprintf("%s: el máximo del Auto Scaling (%d) supera 10 (RNF-15)", [rc.address, rc.change.after.max_size])
}

# RNF-22: nada abierto a todo internet
deny contains msg if {
	some rc in input.resource_changes
	rc.type == "aws_vpc_security_group_ingress_rule"
	rc.change.after.cidr_ipv4 == "0.0.0.0/0"
	msg := sprintf("%s: regla de entrada abierta a 0.0.0.0/0 (RNF-22)", [rc.address])
}

deny contains msg if {
	some rc in input.resource_changes
	rc.type == "aws_security_group"
	some regla in rc.change.after.ingress
	"0.0.0.0/0" in regla.cidr_blocks
	msg := sprintf("%s: regla de entrada abierta a 0.0.0.0/0 (RNF-22)", [rc.address])
}

# Práctica de gobierno: etiquetar todo
deny contains msg if {
	some rc in input.resource_changes
	tags := rc.change.after.tags_all
	some clave in {"Proyecto", "Entorno", "ManagedBy"}
	not tags[clave]
	msg := sprintf("%s: falta la etiqueta %s", [rc.address, clave])
}