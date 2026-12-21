"""Grant the Neuron operator service account permission to manage KMM Modules.

KMM v2.5.5/v2.7.3/v2.8.1+ (CVE-2026-155139) ships a cluster-scoped ValidatingAdmissionPolicy
("kmm-resource-access", CVE-2026-155139) that denies create/update of
Module and BootModuleConfig resources unless the requester holds the
matching custom verb on the target Namespace object:

  - Module           -> manage-kmm-modules
  - BootModuleConfig -> manage-kmm-bootmoduleconfigs

The policy is enforced by the API server, so the failure surfaces as a
bare admission denial on the writer's side, not in KMM's logs. The grant is
additive and harmless on clusters running older KMM versions, which do not
check the verb.

See Red Hat solution 7151436 and KMM documentation "Permission to manage
modules" (docs/mkdocs/documentation/configure.md).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from operators.constants import NAMESPACE_NEURON, NEURON_OPERATOR_SERVICE_ACCOUNT

if TYPE_CHECKING:
    from operators.oc import OcRunner

KMM_MODULE_ACCESS_NAME = f"manage-kmm-modules-{NAMESPACE_NEURON}"


def ensure_kmm_module_access_grant(oc: OcRunner) -> None:
    """Idempotently create the ClusterRole/ClusterRoleBinding granting the
    Neuron operator service account the manage-kmm-modules verb on the
    operator namespace."""
    print(
        f"  Ensuring KMM module access grant {KMM_MODULE_ACCESS_NAME} "
        f"for service account {NAMESPACE_NEURON}/{NEURON_OPERATOR_SERVICE_ACCOUNT}"
    )
    oc.apply_stdin(f"""\
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: {KMM_MODULE_ACCESS_NAME}
  labels:
    app.kubernetes.io/managed-by: neuron-ci
rules:
  - apiGroups: [""]
    resources: ["namespaces"]
    resourceNames: ["{NAMESPACE_NEURON}"]
    verbs: ["manage-kmm-modules"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: {KMM_MODULE_ACCESS_NAME}
  labels:
    app.kubernetes.io/managed-by: neuron-ci
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: {KMM_MODULE_ACCESS_NAME}
subjects:
  - kind: ServiceAccount
    name: {NEURON_OPERATOR_SERVICE_ACCOUNT}
    namespace: {NAMESPACE_NEURON}
""")


def delete_kmm_module_access_grant(oc: OcRunner) -> None:
    """Delete the ClusterRoleBinding and ClusterRole created by
    ensure_kmm_module_access_grant. No-op when they do not exist."""
    print(f"  Deleting KMM module access grant {KMM_MODULE_ACCESS_NAME}")
    oc.run("delete", "clusterrolebinding", KMM_MODULE_ACCESS_NAME,
           "--ignore-not-found=true", timeout=30)
    oc.run("delete", "clusterrole", KMM_MODULE_ACCESS_NAME,
           "--ignore-not-found=true", timeout=30)
