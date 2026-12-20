// Pure UI projection of a server response. Not the authority for access.
const labels=Object.freeze({
  signed_out:"Logga in",unregistered:"Skapa medlemsprofil",free:"Registrerad medlem",
  pending:"Inväntar betalningsbekräftelse",paid:"Betalande medlem",
  payment_failed:"Betalningen är inte bekräftad",cancelled:"Abonnemang avslutat",
  refunded:"Betalning återbetald",disputed:"Betalning under utredning",
  expired:"Betalperioden har löpt ut",unavailable:"Medlemsstatus kan inte verifieras",
  not_found:"Betalningsstatus kan inte visas"
});
export function membershipPresentation(response){
  const valid=response && typeof response==="object"&&Object.hasOwn(labels,response.status)&&
    typeof response.canStartCheckout==="boolean"&&typeof response.paidAccess==="boolean"&&
    response.paidAccess===(response.status==="paid")&&
    response.canStartCheckout===(["free","pending"].includes(response.status));
  if(!valid)return {label:labels.unavailable,showCheckout:false,showPaidBadge:false};
  return {label:labels[response.status],showCheckout:response.canStartCheckout,
    showPaidBadge:response.paidAccess};
}
