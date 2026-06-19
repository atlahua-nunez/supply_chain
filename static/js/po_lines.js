export function addPoLines(){
    const poLine = document.querySelector('.po-line-items');
    const lastChild = poLine.lastElementChild;
    
    const newRow = lastChild.cloneNode(true);
    /*const newIndex = document.querySelectorAll('tr').length;*/
    const newIndex = poLine.children.length;
    console.log(`NewIndex length = ${newIndex}`);

    const inputs = newRow.querySelectorAll("input");
    // inputs.forEach(input => {
    //     const partNumber = `input[name^="line_item-${newIndex}"]`;
    //     input.name = partNumber;
    //     input.value = '';
    // });
    inputs.forEach(input => {
        const nameWithoutIndex = input.name.replace(/\d+$/, newIndex);
        input.name = nameWithoutIndex;
        input.value = ''; 
    });


    newRow.querySelector('td').textContent = `Line Item ${newIndex + 1}`;

    poLine.appendChild(newRow);
    return false;
};

const addButton = document.querySelector('#add-line-btn');

if (addButton) {
    addButton.addEventListener('click', addPoLines);
}

