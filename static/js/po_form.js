import { calculateLineTotal, poTotal } from './po_totals.js';
import { fetchData } from './po_fetch.js';
import { addPoLines } from './po_lines.js';


export function initializePoForm(){
    const tbody = document.querySelector('.po-line-items');
    
    console.log('tbody:', tbody);

    if (!tbody) return;
    fieldToUpper(tbody);

    tbody.addEventListener('input', (e) => {

        const target = e.target;
        const row = target.closest("tr");

        // PART NUMBER
        if(target.matches('.part-number')) {
            const partNumber = target.value;
            let url = `/get_part/${partNumber}`

            fetchData(url, row);
        };

        // QTY O PRICE
        if(
            target.matches('.part-qty') ||
            target.matches('.part-price')
        ) {
            calculateLineTotal(row);
            poTotal();
        };
        
    });
};

document.addEventListener('DOMContentLoaded', initializePoForm);



function fieldToUpper(){
        const tbody = document.querySelector('.po-line-items');

        tbody.addEventListener('input', (e) =>{
            const target = e.target;
            e.target.value = e.target.value.toUpperCase();
        });
};

// document.addEventListener('DOMContentLoaded', () => {
//     const tbody = document.querySelector('.po-line-items');
//     fieldToUpper();

//     tbody.addEventListener('input', (e) => {

//         const target = e.target;
//         const row = target.closest("tr");

//         // PART NUMBER
//         if(target.matches('input[name$="part_number"]')) {

//             let partNumber = target.value.toUpperCase();

//             fetch(`/get_part/${partNumber}`)
//                 .then(response => response.json())
//                 .then(data => {

//                     if(data.error) return;

//                     row.querySelector("input[name$='part_description']").value = data.description;
//                     row.querySelector("input[name$='part_unit']").value = data.unit;
//                     row.querySelector("input[name$='part_price']").value = data.price;

//                     calculateLineTotal(row);
//                 });
//         };

//         // QTY O PRICE
//         if(
//             target.matches('input[name$="part_qty"]') ||
//             target.matches('input[name$="part_price"]')
//         ) {
//             calculateLineTotal(row);
//             poTotal();
//         };
        
//     });
// });