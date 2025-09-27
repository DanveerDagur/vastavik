function ErrorMessage({ foodItems }) {
  return <>{foodItems.length === 0 && <p>Kuch nahi bana :&#x28;</p>}</>;
}

export default ErrorMessage;
