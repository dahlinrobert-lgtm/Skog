import {membershipPresentation} from "../../fixtures/customer-membership-view-fixture.mjs";
// Explicitly a static visual preview. Only synthetic independently chosen responses;
// no provider call, no actual checkout, no real Auth, no protected data access.
const el=id=>document.getElementById(id);
function render(status){
  const view=membershipPresentation({status,canStartCheckout:status==="free"||status==="pending",
    paidAccess:status==="paid"});
  el("status").textContent=view.label;
  el("paid").hidden=!view.showPaidBadge;
  el("checkout").hidden=!view.showCheckout;
  el("return").hidden=status!=="pending";
}
el("scenario").onchange=()=>render(el("scenario").value);
el("checkout").onclick=()=>{el("scenario").value="pending";render("pending");};
render("free");
