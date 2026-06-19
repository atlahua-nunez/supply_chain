export function poTotal() {
    let poTotalAmount = 0;

    document.querySelectorAll(
        ".line-total"
    ).forEach(input => {

        poTotalAmount += parseFloat(input.value) || 0;

    });
    document.querySelector(".po-total input").value = poTotalAmount.toFixed(2);
    /*const lineTotal = document.querySelectorAll("input[name$='part_line_total']");
    let poTotal = 0;

    lineTotal.forEach(event => {
        const value = parseFloat(event.value) || 0;
        poTotal += value;
    });*/
};




export function calculateLineTotal(row){
    let qty = parseFloat(row.querySelector(".part-qty").value) || 0;
    let price = parseFloat(row.querySelector(".part-price").value) || 0;
    row.querySelector(".line-total").value = qty * price;

};