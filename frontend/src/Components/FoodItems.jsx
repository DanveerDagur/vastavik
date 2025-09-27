import styles from "./FoodItems.module.css";

function FoodItems({ foodItems, handleOnClick }) {
  return (
    <>
      <ul className="list-group">
        {foodItems.map((item) => (
          <li key={item} className="list-group-item">
            {item}
            <button
              type="button"
              className={`${styles.button} btn btn-info`}
              onClick={handleOnClick}
            >
              Buy
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}

export default FoodItems;
